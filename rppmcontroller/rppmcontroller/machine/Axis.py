from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
from typing_extensions import override

from rppmcontroller.behavior.CycleStepResult import CycleStepResult
from rppmcontroller.behavior.CycleStepResultEnum import CycleStepResultEnum
from rppmcontroller.machine.AxisConfig import AxisConfig
from rppmcontroller.machine.MachineParameters import AxisParameters, \
    PIDParameters, ApproachParameters
from rppmcontroller.machine.PIDController import DiscretePIDController
from rppmcontroller.utils.Counter import Counter
from rppmcontroller.utils.ImpulseCounter import ImpulseCounter
from rppmcontroller.utils.PlusMinusStop import PlusMinusStop
from rppmcontroller.utils.csv import CSVWriter

_DEFAULT_PWM_VALUE = 100


class Axis:

    @staticmethod
    def from_parameters(parameters: AxisParameters,
                        name: str | None = None) -> Axis:
        """
        Create a new Encoder type axis based on the given parameters
        :param parameters: The parameters to configure the axis
        :param name: A name to be used in debug messages
        :return: The created axis
        """
        tolerance = parameters.tolerance if parameters.tolerance is not None else 0
        pid_parameters = parameters.control_parameters if isinstance(parameters.control_parameters,
                                                                     PIDParameters) else None
        pid_controller = DiscretePIDController.from_parameters(pid_parameters,
                                                               debug_name=name) if pid_parameters is not None else None
        approach_control = parameters.control_parameters if isinstance(
            parameters.control_parameters,
            ApproachParameters) else None
        csv_writer = CSVWriter(parameters.csv_log_file) if parameters.csv_log_file is not None else None
        return Axis(tolerance=tolerance,
                    max_counter_value=parameters.max_counter_value,
                    pid_controller=pid_controller,
                    approach_control=approach_control,
                    allowed_overshoots=parameters.allowed_overshoots,
                    name=name,
                    csv_writer=csv_writer)

    def __init__(self,
                 tolerance: int,
                 max_counter_value: int | None = None,
                 *,
                 pwm_standard_speed: int = 100,
                 pid_controller: DiscretePIDController | None = None,
                 approach_control: ApproachParameters | None = None,
                 allowed_overshoots: int | None = None,
                 name: str | None = None,
                 csv_writer: CSVWriter | None = None):
        """
        constructor creates ImpulseCounter object if necessary
        :param tolerance: How much tolerance the axis may have
        :param max_counter_value: If the counter exceeds this value, the axis
        :param pwm_standard_speed: How fast the axis should move normally
        :param pid_controller: A PID controller to use for this axis
        :param approach_control: How approach based control will be applied - will be ignored when a pid controller is used
        will not move to higher counter-values
        :param allowed_overshoots: How often the target value may be overshot before the movement will be aborted and the target is considered reached
        :param name: A name to be used in debug messages
        :param csv_writer: A CSV writer to use for logging data
        """
        self._counter = Counter()
        self.__tolerance = tolerance
        self.__standard_speed = pwm_standard_speed
        self.__approach_control = approach_control
        self.__max_counter_value = max_counter_value
        self.__pid_controller = pid_controller
        self.__overshoot_tracker = _OvershootTracker(allowed_overshoots=allowed_overshoots,
                                                     debug_name=name) if allowed_overshoots is not None else None
        self.__name = name
        self.__csv_writer = csv_writer
        if csv_writer is not None:
            csv_writer.delete_file()
            csv_writer.write(["current_position", "target_position",
                              "direction", "overshoot_count"])

        # current input state
        self.__at_ref_switch: bool = False
        """Whether the axis has reached and pressed the ref-switch"""
        self._counter_input: int = 0
        """The current value of the counter"""

        # outputs
        self.__output_plus = False
        """Whether the axis should move to larger values, away from the ref-switch"""
        self.__output_minus = False
        """Whether the axis should move to smaller values, towards the ref-switch"""
        self.__pwm_output: int = pwm_standard_speed
        """How quickly the axis should move, 100 means 100%. Most motors need at least 15 or similar to move at all."""

        # play values; those and the tolerances are fully ignored, when a pid controller is used.
        self.play = 8

    def _debug(self, msg: str) -> None:
        logging.debug(f"[{self.__name}]: {msg}" if self.__name is not None else msg)

    def _warn(self, msg: str) -> None:
        logging.warning(f"[{self.__name}]: {msg}" if self.__name is not None else msg)

    @property
    def counterValueCurrent(self):
        return self._counter.counter

    @counterValueCurrent.setter
    def counterValueCurrent(self, value):
        self._counter.counter = value

    @property
    def endpos(self):
        return self.__at_ref_switch

    @property
    def counterinput(self):
        return self._counter_input

    @property
    def outputplus(self):
        return self.__output_plus

    @property
    def outputminus(self):
        return self.__output_minus

    @property
    def pwm_output(self) -> int:
        return self.__pwm_output

    @property
    def tolerance(self) -> int:
        return self.__tolerance + self.play

    def update(self, at_end_pos: bool, current_counter_input: int) -> None:
        """
        Informs this Axis about the current values

        :param at_end_pos: Whether the Axis has reached its end-switch
        :param current_counter_input: The current counter value
        :return: None
        """
        self.__at_ref_switch = at_end_pos
        self._counter_input = current_counter_input

    def howtoCounterPos(self,
                        counterGoal: int,
                        counterCurrent: int,
                        tolerance: int) -> PlusMinusStop:
        """method to determine which way the axis needs to rotate"""

        # sanitize counterGoal input
        if counterGoal < 0:
            counterGoal = 0

        if counterGoal > counterCurrent + tolerance:
            return PlusMinusStop.PLUS

        # "handle" overflow
        # assume overflow if counter greater than 4 million
        if counterGoal < counterCurrent - tolerance and counterCurrent > 4E6:
            self._debug('handled overflow')
            return PlusMinusStop.PLUS

        if counterGoal < counterCurrent - tolerance:
            return PlusMinusStop.MINUS

        return PlusMinusStop.STOP

    def config_would_exceed_max_counter_value(self, axis_config: AxisConfig) \
        -> Optional[OutOfReachError]:
        """
        Checks whether the counter-goal specified by the config would exceed
        the maximum counter-value

        Example:
        .. code-block:: python

            error = axis.config_would_exceed_max_counter_value(config)
            if error:  # `error` itself will always evaluate to `True`
                raise error

        :param axis_config: An AxisConfig specifying where to move to
        :return: A `MaxValueExceededError` if the goal exceeds the maximum
            counter-value, otherwise `None`
        """
        return self.goal_would_exceed_max_counter_value(
            axis_config.counter_goal)

    def goal_would_exceed_max_counter_value(self, counter_goal: int) \
        -> OutOfReachError | None:
        """
        Checks whether the specified counter-goal would exceed the maximum
        counter-value

        Example:
        .. code-block:: python

            error = axis.goal_would_exceed_max_counter_value(4000)
            if error:  # `error` itself will always evaluate to `True`
                raise error

        :param counter_goal: A counter-goal to check
        :return: A `MaxValueExceededError` if the goal exceeds the maximum
            counter-value, otherwise `None`
        """
        return OutOfReachError(counter_goal, self.__max_counter_value) \
            if self.__max_counter_value is not None and counter_goal > self.__max_counter_value \
            else None

    def aim_for(self, target: AxisConfig) -> AimFeedback:
        """
        Configures the outputs of this axis to reach the specified config.
        :param target: A target configuration to reach
        :return: Feedback indicating whether the target has been reached or
        whether an error occurred
        """
        # To improve precision, consider a move to 0 as a move to
        # ref-switch
        counter_goal = target.counter_goal
        if target.end_position or counter_goal <= 0:
            target_reached = self.go_to_ref_switch()
            direction = self.calculate_direction()
            self._reset_overshoot_tracker(reason="going to ref-switch")
            self.__log_to_csv(counter_goal=0)
            return AimFeedback(target_reached, direction)

        if error := self.goal_would_exceed_max_counter_value(counter_goal):
            return AimFeedback(target_reached=False,
                               direction=PlusMinusStop.STOP,
                               out_of_reach_error=error)

        target_reached = self._go_to_positive_counter_value(counter_goal)
        direction = self.calculate_direction()

        if error := self._detect_overshoot(counter_goal, direction):
            return AimFeedback(target_reached=False,
                               direction=PlusMinusStop.STOP,
                               overshoot_limit_exceeded_error=error)

        self.__log_to_csv(counter_goal=counter_goal)
        return AimFeedback(target_reached, direction)

    def __log_to_csv(self, *, counter_goal: int) -> None:
        if self.__csv_writer is None:
            return

        current_position = self.counterValueCurrent
        target_position = counter_goal
        direction = self.calculate_direction()
        overshoot_count = self.__overshoot_tracker.overshoot_count if self.__overshoot_tracker is not None else None
        self.__csv_writer.write([current_position, target_position, direction,
                                 overshoot_count])

    def _detect_overshoot(self,
                          counter_goal: int,
                          direction: PlusMinusStop) -> OvershootLimitExceededError | None:
        tracker = self.__overshoot_tracker
        if tracker is None:
            return None

        self._debug(f"Checking for overshoot: ({counter_goal}, {direction}) -> {tracker}")

        target_changed = tracker.last_target != counter_goal
        if target_changed:
            tracker.reset(reason="target changed")
            tracker.last_target = counter_goal
            tracker.last_direction = direction
            return None

        tracked_direction = tracker.last_direction

        # Track direction changes which invert the direction
        positive_direction_change = tracked_direction is PlusMinusStop.MINUS and direction is PlusMinusStop.PLUS
        negative_direction_change = tracked_direction is PlusMinusStop.PLUS and direction is PlusMinusStop.MINUS
        direction_inverted = positive_direction_change or negative_direction_change

        if direction is not PlusMinusStop.STOP:
            tracker.last_direction = direction

        if not direction_inverted:
            return None

        self._warn(f"Detected overshoot of {self.counterValueCurrent - counter_goal} for direction {direction}")
        tracker.overshoot_count += 1

        limit = tracker.allowed_overshoots
        limit_exceeded = tracker.overshoot_count > limit
        if not limit_exceeded:
            return None

        return OvershootLimitExceededError(limit)

    def _reset_overshoot_tracker(self, *, reason: str | None = None):
        if self.__overshoot_tracker is not None:
            self.__overshoot_tracker.reset(reason=reason)

    def _go_to_positive_counter_value(self, counter_goal: int) -> bool:
        """
        Moves this axis to a given positive counter value.

        It is the callers responsibility to ensure that the counter goal is
        positive.
        :param counter_goal: A positive counter value to reach
        :return: Whether that counter value is reached
        """
        assert counter_goal > 0

        self._update_current_counter_value()

        target_reached = self.__set_output_values_for_target(counter_goal)
        if target_reached:
            # no further break checks needed
            return True

        # extra check to make sure we are not telling the hardware to
        # move beyond a ref-switch
        is_at_ref_switch = self.__at_ref_switch
        moving_towards_ref_switch = self.outputminus
        if is_at_ref_switch and moving_towards_ref_switch:
            self.reset_direction(reason="moving beyond ref-switch")
            self._warn("Prevented moving beyond ref-switch")
            return True

        # extra check to make sure we are not moving further beyond the
        # max counter-value
        max_counter_value_exceeded = self.__max_counter_value is not None and self._counter.counter > self.__max_counter_value
        moving_towards_greater_counter_values = self.outputplus
        if max_counter_value_exceeded and moving_towards_greater_counter_values:
            self.reset_direction(reason="moving beyond max counter value")
            self._warn("Prevented moving beyond max counter value")
            return True

        return False

    def __set_output_values_for_target(self, counter_goal: int) -> bool:
        """
        Set the output values to reach the given counter goal
        :param counter_goal: A counter goal to reach
        :return: True when the counter goal is reached
        """
        pid_controller = self.__pid_controller
        if pid_controller is not None:
            if counter_goal != pid_controller.target.get():
                pid_controller.reset()
                pid_controller.target.set(counter_goal)

            pwm = pid_controller.process(self.counterValueCurrent)
            self._debug(f"[PID] processing: {self.counterValueCurrent} -> {counter_goal} ... pwm={pwm}")
            self.__pwm_output = abs(pwm)
            self.__output_plus = pwm > 0
            self.__output_minus = pwm < 0
            # don't reset pid here since pid state might be useful for future iterations
            return pwm == 0

        counterPos = self.howtoCounterPos(counter_goal,
                                          self.counterValueCurrent,
                                          self.tolerance)
        self._debug(f"[CounterPos] processing: {self.counterValueCurrent} -> {counter_goal} (+-{self.tolerance}) ... dir={counterPos}")
        self.__output_plus = counterPos is PlusMinusStop.PLUS
        self.__output_minus = counterPos is PlusMinusStop.MINUS
        self.__pwm_output = self.get_pwm_speed_to_approach(AxisConfig.to_counter_goal(
            counter_goal))
        return counterPos is PlusMinusStop.STOP

    def go_to_ref_switch(self) -> bool:
        """
        Sets the output of this axis to move towards the reference switch
        :return: Whether the reference switch is reached
        """
        if self.__at_ref_switch:
            self.reset_direction(reason="reached ref-switch")
            return True

        # update outputs
        # the ref-switch resets the counter value -> always move at full
        # speed so we actually hit it in the same spot for better accuracy
        self.__output_minus = True
        self.__output_plus = False
        self.__pwm_output = self.__standard_speed

        # update internal values
        self._update_current_counter_value()

        return False

    def _update_current_counter_value(self) -> None:
        """
        Overrides the counter value of the _counter based on the current
        __counter_input.

        For encoder axes, this will be a 1:1 mapping. For impulse counter axes,
        a direction based computation will be performed.
        The direction used in that case will be determined by the current outputs.
        :return: None
        """
        self.counterValueCurrent = self._counter_input

    def calculate_direction(self) -> PlusMinusStop:
        """
        Calculates the direction the axis is currently moving in based on
        the current outputs
        :return: The direction the axis is currently moving in
        """
        if self.outputplus == self.outputminus:
            return PlusMinusStop.STOP

        return PlusMinusStop.PLUS if self.outputplus else PlusMinusStop.MINUS

    def isCloseFromEnd(self,
                       axis_config: AxisConfig,
                       approachTol: int) -> bool:
        targetPos = axis_config.counter_goal
        counterCurrent = self._counter.counter

        if targetPos - approachTol > counterCurrent:
            return False
        elif targetPos + approachTol < counterCurrent:
            return False
        else:
            return True

    def get_pwm_speed_to_approach(self, target_position: AxisConfig) -> int:
        """
        Calculates the PWM speed to approach a given target position from the
        current position of the axis
        :param target_position: A position or configuration to approach
        :return: The pwm speed to use in the approach
        """
        if self.__approach_control is not None and not target_position.to_end_position() and self.isCloseFromEnd(
            target_position,
            self.__approach_control.approach_tolerance):
            return self.__approach_control.approach_speed

        return self.__standard_speed

    def reset_direction(self, *, reason: str | None = None) -> None:
        self.__output_minus = False
        self.__output_plus = False
        self.__pwm_output = self.__standard_speed
        if reason is not None:
            logging.debug(f"Resetting direction: {reason}")

        if self.__pid_controller is not None:
            self.__pid_controller.reset()


class ImpulseCounterAxis(Axis):
    """
    An axis which uses an ImpulseCounter instead of a normal counter
    """

    def __init__(self,
                 tolerance: int,
                 max_counter_value: int | None = None,
                 *,
                 pwm_standard_speed: int = 100,
                 pid_controller: DiscretePIDController | None = None,
                 approach_control: ApproachParameters | None = None,
                 allowed_overshoots: int | None = None):
        super().__init__(tolerance, max_counter_value,
                         pwm_standard_speed=pwm_standard_speed,
                         pid_controller=pid_controller,
                         approach_control=approach_control,
                         allowed_overshoots=allowed_overshoots)
        self._counter = ImpulseCounter()
        self.play = 2
        self.__first = True

    @override
    def _update_current_counter_value(self) -> None:
        direction = self.calculate_direction()
        if direction == PlusMinusStop.STOP:
            return

        self.counterValueCurrent = self._counter.compute(self._counter_input,
                                                         direction)
        self._debug(f"currentCounterValue: {self.counterValueCurrent}")

        # impulse counters usually rely on the previous direction, which
        # might be nonsense in some edge cases
        self.__reset_counter_if_needed()

    def __reset_counter_if_needed(self) -> None:
        """
        Resets the current counter value to zero on the first call of this
        method or when the ref-switch is reached.
        :return: None
        """
        if not self.__first and not self.endpos:
            return

        self.__first = False
        self._debug("Reset counter here here here here here here")
        self.counterValueCurrent = 0


@dataclass
class AimFeedback:
    """Accumulates feedback for a movement instruction"""
    target_reached: bool
    """Whether the target config has been reached. Will be False when an error occurred."""
    direction: PlusMinusStop
    """If the internal axis counter is an impulse counter, then the direction of the movement, otherwise None"""
    out_of_reach_error: OutOfReachError | None = None
    """An error that occurs when the target lies beyond the axis limits"""
    overshoot_limit_exceeded_error: OvershootLimitExceededError | None = None
    """An error that occurs when the axis has overshot the target too many times"""

    @property
    def error(self) -> AxisError | None:
        """Returns any error that occurred"""
        return self.out_of_reach_error if self.out_of_reach_error is not None else self.overshoot_limit_exceeded_error


class AxisError(Exception, ABC):
    """Base class for errors that occur during axis movement"""

    @property
    @abstractmethod
    def message(self) -> str:
        """A descriptive message of the error"""

    def as_abort(self) -> CycleStepResult:
        """
        Convert this into a CycleStepResult with result ABORTED_ERROR
        :return: An aborting CycleStepResult
        """
        return CycleStepResult(CycleStepResultEnum.ABORTED_ERROR, self.message)

    def __bool__(self):
        """Ensure that if statements can be used to check presence of errors"""
        return True

    def __str__(self) -> str:
        return self.message


class OutOfReachError(AxisError):
    """
    Indicates that a move to a specific configuration would exceed the
    maximum counter-value
    """

    def __init__(self, requested_counter_value: int, max_counter_value: int):
        self.__requested_counter_value = requested_counter_value
        self.__max_counter_value = max_counter_value

    @override
    @property
    def message(self) -> str:
        return (f"Movement to counter-value {self.__requested_counter_value} "
                f"would exceed maximum counter-value of {self.__max_counter_value}")


class OvershootLimitExceededError(AxisError):
    """Indicates that an axis has overshot its target value too often"""

    def __init__(self, limit: int):
        """
        Create a new error
        :param limit: The limit for how many overshoots are allowed
        """
        self.__limit = limit

    @override
    @property
    def message(self) -> str:
        return f"Axis has overshot its target value {self.__limit + 1} times"


@dataclass
class _OvershootTracker:
    allowed_overshoots: int
    last_target: int | None = None
    last_direction: PlusMinusStop = PlusMinusStop.STOP
    overshoot_count: int = 0
    debug_name: str | None = None

    def __debug(self, msg: str) -> None:
        logging.debug(f"[{self.debug_name}]: {msg}" if self.debug_name is not None else msg)

    def reset(self, *, reason: str | None = None):
        self.__debug("Resetting overshoot tracker" f": {reason}" if reason is not None else "")
        self.last_target = None
        self.last_direction = PlusMinusStop.STOP
        self.overshoot_count = 0

    def __repr__(self) -> str:
        return (
            f"_OvershootTracker(allowed_overshoots={self.allowed_overshoots}, "
            f"last_target={self.last_target}, "
            f"last_direction={self.last_direction}, "
            f"overshoot_count={self.overshoot_count})")
