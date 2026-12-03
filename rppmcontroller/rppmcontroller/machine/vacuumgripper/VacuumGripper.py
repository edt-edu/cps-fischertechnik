from __future__ import annotations

import logging
from typing import Any, Callable, Dict, List
from typing_extensions import override, deprecated

from rppmcontroller.behavior.CycleStepResult import CycleStepResult
from rppmcontroller.behavior.CycleStepResultEnum import CycleStepResultEnum
from rppmcontroller.behavior.decoratorFunctions import cycle_step_function
from rppmcontroller.machine.Axis import Axis
from rppmcontroller.machine.AxisBoolThreeD import AxisBoolThreeD
from rppmcontroller.machine.AxisConfig import AxisConfig
from rppmcontroller.machine.AxisMonitor import (NamedAxisMonitor)
from rppmcontroller.machine.Machine import Machine
from rppmcontroller.machine.MachineParameters import ApproachParameters
from rppmcontroller.machine.Position import Position
from rppmcontroller.machine.RequestedParameter import RequestedParameter
from rppmcontroller.machine.ResetHelper import ResetHelper
from rppmcontroller.machine.Runner import TransitioningMachine, Runner
from rppmcontroller.machine.vacuumgripper.VacuumGripperConfig import \
    VacuumGripperConfig
from rppmcontroller.machine.vacuumgripper.VacuumGripperParameters import \
    VacuumGripperParameters
from rppmcontroller.protocol.decoratorFunctions import \
    protocol_command_function
from rppmcontroller.utils.CyclicWaiter import CyclicWaiter
from rppmcontroller.utils.csv import CSVWriter
from rppmcontroller.utils.pretty_print import shortBoolStr


# no inspection for deprecation here since we explicitly handle deprecation
# noinspection PyDeprecation
def _apply_legacy_support(parameters: VacuumGripperParameters):
    legacy_pwm_standard_speed = parameters.pwm_standard_speed
    if legacy_pwm_standard_speed is not None:
        _warn_about_legacy_option("pwm_standard_speed",
                                  ["horizontal_axis_parameters.pwm_standard_speed",
                                   "vertical_axis_parameters.pwm_standard_speed",
                                   "rotational_axis_parameters.pwm_standard_speed"])
        parameters.horizontal_axis_parameters.pwm_standard_speed = legacy_pwm_standard_speed
        parameters.vertical_axis_parameters.pwm_standard_speed = legacy_pwm_standard_speed
        parameters.rotational_axis_parameters.pwm_standard_speed = legacy_pwm_standard_speed
    else:
        parameters.pwm_standard_speed = min(parameters.horizontal_axis_parameters.pwm_standard_speed,
                                            parameters.vertical_axis_parameters.pwm_standard_speed,
                                            parameters.rotational_axis_parameters.pwm_standard_speed)

    legacy_pwm_vertical_speed = parameters.pwm_vertical_approach_speed
    if isinstance(parameters.vertical_axis_parameters.control_parameters,
                  ApproachParameters):
        if legacy_pwm_vertical_speed is not None:
            _warn_about_legacy_option("pwm_vertical_approach_speed",
                                      ["vertical_axis_parameters.control_parameters.approach_speed"])
            parameters.vertical_axis_parameters.control_parameters.approach_speed = legacy_pwm_vertical_speed
        else:
            parameters.pwm_vertical_approach_speed = parameters.vertical_axis_parameters.control_parameters.approach_speed
    else:
        if legacy_pwm_vertical_speed is not None:
            _warn_about_legacy_option("pwm_vertical_approach_speed",
                                      ["pwm_vertical_approach_speed = None"])
        else:
            parameters.pwm_vertical_approach_speed = parameters.vertical_axis_parameters.pwm_standard_speed

    legacy_pwm_horizontal_speed = parameters.pwm_horizontal_approach_speed
    if isinstance(parameters.horizontal_axis_parameters.control_parameters,
                  ApproachParameters):
        if legacy_pwm_horizontal_speed is not None:
            _warn_about_legacy_option("pwm_horizontal_approach_speed",
                                      ["horizontal_axis_parameters.control_parameters.approach_speed"])
            parameters.horizontal_axis_parameters.control_parameters.approach_speed = legacy_pwm_horizontal_speed
        else:
            parameters.pwm_horizontal_approach_speed = parameters.horizontal_axis_parameters.control_parameters.approach_speed
    else:
        if legacy_pwm_horizontal_speed is not None:
            _warn_about_legacy_option("pwm_horizontal_approach_speed",
                                      ["pwm_horizontal_approach_speed = None"])
        else:
            parameters.pwm_horizontal_approach_speed = parameters.horizontal_axis_parameters.pwm_standard_speed

    legacy_pwm_rotational_speed = parameters.pwm_rotational_approach_speed
    if isinstance(parameters.rotational_axis_parameters.control_parameters,
                  ApproachParameters):
        if legacy_pwm_rotational_speed is not None:
            _warn_about_legacy_option("pwm_rotational_approach_speed",
                                      ["rotational_axis_parameters.control_parameters.approach_speed"])
            parameters.rotational_axis_parameters.control_parameters.approach_speed = legacy_pwm_rotational_speed
        else:
            parameters.pwm_rotational_approach_speed = parameters.rotational_axis_parameters.control_parameters.approach_speed
    else:
        if legacy_pwm_rotational_speed is not None:
            _warn_about_legacy_option("pwm_rotational_approach_speed",
                                      ["pwm_rotational_approach_speed = None"])
        else:
            parameters.pwm_rotational_approach_speed = parameters.rotational_axis_parameters.pwm_standard_speed

    legacy_pwm_approach_tolerance = parameters.pwm_approach_tolerance
    if legacy_pwm_approach_tolerance is not None:
        _warn_about_legacy_option("pwm_approach_tolerance",
                                  ["vertical_axis_parameters.control_parameters.approach_tolerance",
                                   "horizontal_axis_parameters.control_parameters.approach_tolerance",
                                   "rotational_axis_parameters.control_parameters.approach_tolerance"])
        if isinstance(parameters.vertical_axis_parameters.control_parameters,
                      ApproachParameters):
            parameters.vertical_axis_parameters.control_parameters.approach_tolerance = legacy_pwm_approach_tolerance
        if isinstance(parameters.horizontal_axis_parameters.control_parameters,
                      ApproachParameters):
            parameters.horizontal_axis_parameters.control_parameters.approach_tolerance = legacy_pwm_approach_tolerance
        if isinstance(parameters.rotational_axis_parameters.control_parameters,
                      ApproachParameters):
            parameters.rotational_axis_parameters.control_parameters.approach_tolerance = legacy_pwm_approach_tolerance
    else:
        # just select any value that is set
        if isinstance(parameters.vertical_axis_parameters.control_parameters,
                      ApproachParameters):
            parameters.pwm_approach_tolerance = parameters.vertical_axis_parameters.control_parameters.approach_tolerance
        elif isinstance(parameters.horizontal_axis_parameters.control_parameters,
                        ApproachParameters):
            parameters.pwm_approach_tolerance = parameters.horizontal_axis_parameters.control_parameters.approach_tolerance
        elif isinstance(parameters.rotational_axis_parameters.control_parameters,
                        ApproachParameters):
            parameters.pwm_approach_tolerance = parameters.rotational_axis_parameters.control_parameters.approach_tolerance
        else:
            parameters.pwm_approach_tolerance = 100

    if parameters.max_horizontal_counter_value is not None:
        _warn_about_legacy_option("max_horizontal_counter_value",
                                  ["horizontal_axis_parameters.max_counter_value"])
        parameters.horizontal_axis_parameters.max_counter_value = parameters.max_horizontal_counter_value
    else:
        parameters.max_horizontal_counter_value = parameters.horizontal_axis_parameters.max_counter_value

    if parameters.max_vertical_counter_value is not None:
        _warn_about_legacy_option("max_vertical_counter_value",
                                  ["vertical_axis_parameters.max_counter_value"])
        parameters.vertical_axis_parameters.max_counter_value = parameters.max_vertical_counter_value
    else:
        parameters.max_vertical_counter_value = parameters.vertical_axis_parameters.max_counter_value

    if parameters.max_rotational_counter_value is not None:
        _warn_about_legacy_option("max_rotational_counter_value",
                                  ["rotational_axis_parameters.max_counter_value"])
        parameters.rotational_axis_parameters.max_counter_value = parameters.max_rotational_counter_value
    else:
        parameters.max_rotational_counter_value = parameters.rotational_axis_parameters.max_counter_value


def _warn_about_legacy_option(option: str, better: List[str]) -> None:
    alternative = "' or '".join(better)
    logging.warning(f"[DEPRECATION] Your setup is still setting the legacy option '{option}', please use '{alternative}' instead")


class VacuumGripper(Machine, TransitioningMachine[VacuumGripperConfig]):

    def __init__(self,
                 id1: str,
                 parameters: VacuumGripperParameters | None = None):
        if parameters is None:
            parameters = VacuumGripperParameters()

        # support for legacy configuration
        _apply_legacy_support(parameters)

        self.__parameters = parameters

        # inputs
        self.__vacuumSensArmEndIn = False
        self.__vacuumSensVerticalEndUp = False
        self.__vacuumSensRotEnd = False

        # outputs
        self.__vacuumActArmOut = False
        self.__vacuumActArmIn = False
        self.__vacuumActVerticalDown = False
        self.__vacuumActVerticalUp = False
        self.__vacuumActRotRight = False
        self.__vacuumActRotLeft = False
        self.__vacuumActCompressorOn = False
        self.__vacuumActValve = False
        self.__pwmVertical = 0
        self.__pwmHorizontal = 0
        self.__pwmRotational = 0
        self.reset_pwm_CycleStep()

        # encoders
        self.__vacuumSensRotEncoderCounter = 0
        self.__vacuumSensVerticalEncoderCounter = 0
        self.__vacuumSensArmEncoderCounter = 0
        self.__axisArm = Axis.from_parameters(parameters.horizontal_axis_parameters,
                                              name="horizontal")
        self.__axisVertical = Axis.from_parameters(parameters.vertical_axis_parameters,
                                                   name="vertical")
        self.__axisRot = Axis.from_parameters(parameters.rotational_axis_parameters,
                                              name="rotational")
        self.__rot_reset_helper = ResetHelper()
        self.__vertical_reset_helper = ResetHelper()
        self.__arm_reset_helper = ResetHelper()
        self.__horizontal_axis_monitor = NamedAxisMonitor.new(
            parameters.horizontal_axis_monitor_parameters,
            self.__axisArm,
            f"{id1} horizontal axis",
            CSVWriter(f"{id1}_horizotal.csv"),
        )
        self.__vertical_axis_monitor = NamedAxisMonitor.new(
            parameters.vertical_axis_monitor_parameters,
            self.__axisVertical,
            f"{id1} vertical axis",
            CSVWriter(f"{id1}_vertical.csv"),
        )
        self.__rotational_axis_monitor = NamedAxisMonitor.new(
            parameters.rotational_axis_monitor_parameters,
            self.__axisRot,
            f"{id1} rotational axis",
            CSVWriter(f"{id1}_rotational.csv"),
        )

        dictMap = {RequestedParameter.REFERENCESWITCHVERTICALAXIS: self.__vacuumSensVerticalEndUp,
                   RequestedParameter.REFERENCESWITCHHORIZONTALAXIS: self.__vacuumSensArmEndIn,
                   RequestedParameter.REFERENCESWITCHROTATE: self.__vacuumSensRotEnd,
                   RequestedParameter.VERTICALAXISSTEP: self.__axisVertical.counterValueCurrent,
                   RequestedParameter.HORIZONTALAXISSTEP: self.__axisArm.counterValueCurrent,
                   RequestedParameter.ROTATESTEP: self.__axisRot.counterValueCurrent,
                   RequestedParameter.MOTORVERTICALAXISUP: self.__vacuumActVerticalUp,
                   RequestedParameter.MOTORVERTICALAXISDOWN: self.__vacuumActVerticalDown,
                   RequestedParameter.MOTORHORIZONTALAXISBACKWARD: self.__vacuumActArmIn,
                   RequestedParameter.MOTORHORIZONTALAXISFORWARD: self.__vacuumActArmOut,
                   RequestedParameter.MOTORROTATECLOCKWISE: self.__vacuumActRotRight,
                   RequestedParameter.MOTORROTATECOUNTERCLOCKWISE: self.__vacuumActRotLeft,
                   RequestedParameter.COMPRESSOR: self.__vacuumActCompressorOn,
                   RequestedParameter.VALVEVACUUM: self.__vacuumActValve,
                   RequestedParameter.PWMVERTICAL: self.__pwmVertical,
                   RequestedParameter.PWMHORIZONTAL: self.__pwmHorizontal,
                   RequestedParameter.PWMROTATION: self.__pwmRotational}
        super().__init__(id1, dictMap)
        TransitioningMachine.__init__(self)

        # helper variables
        self.configReached = False
        self.__is_initialized = False
        self.configGoal = None
        self.previous_isExecuting_log = None
        self.__gripperWaiter = CyclicWaiter(10)

    # noinspection PyDeprecation
    @cycle_step_function()
    def reset_pwm_CycleStep(self) -> CycleStepResult:
        self.pwmVertical = self.parameters.pwm_standard_speed
        self.pwmHorizontal = self.parameters.pwm_standard_speed
        self.pwmRotational = self.parameters.pwm_standard_speed
        return CycleStepResult.done()

    @property
    def parameters(self) -> VacuumGripperParameters:
        return self.__parameters

    @property
    def __reset_helpers(self) -> List[ResetHelper]:
        return [self.vertical_reset_helper, self.rot_reset_helper, self.arm_reset_helper]

    @property
    def mustReset(self) -> bool:
        return all(
            (helper.is_marked_for_reset for helper in self.__reset_helpers))

    @mustReset.setter
    def mustReset(self, value: bool) -> None:
        if value:
            for helper in self.__reset_helpers:
                helper.mark_for_reset()
        else:
            for helper in self.__reset_helpers:
                helper.must_reset()

    @property
    def isInitialized(self) -> bool:
        return self.__is_initialized

    @isInitialized.setter
    def isInitialized(self, value):
        self.__is_initialized = value

    @Machine.isExecuting.getter
    def isExecuting(self) -> bool:
        # noinspection PyDeprecation
        res = (self.isProcessingSequence() or
               self.__vacuumActVerticalUp or
               self.__vacuumActVerticalDown or
               self.__vacuumActRotRight or
               self.__vacuumActRotLeft or
               self.__vacuumActArmOut or
               self.__vacuumActArmIn or
               self.__vacuumActCompressorOn or
               self.__vacuumActValve or
               self.nbMinimumRequiredExecutionCycles != 0 or
               self.is_executing_runner)

        if self.executing_runner is None:
            routine = "None"
        else:
            routine = str(self.executing_runner)

        # log only if message has changed
        isExecuting_log = f'\n\tisExecuting({self.id})={res}\n\tRoutine : {routine}\n\tSensors={self.sensorStatusString()}\n\tActuators= {self.actuatorStatusString()}'
        if isExecuting_log != self.previous_isExecuting_log :
            logging.debug(isExecuting_log)
            self.previous_isExecuting_log = isExecuting_log

        return res

    @property
    def vacuumActCompressorOn(self):
        return self.__vacuumActCompressorOn

    @vacuumActCompressorOn.setter
    def vacuumActCompressorOn(self, value):
        self.__vacuumActCompressorOn = value

    @property
    def vacuumActValve(self):
        return self.__vacuumActValve

    @vacuumActValve.setter
    def vacuumActValve(self, value):
        self.__vacuumActValve = value

    @property
    def pwmVertical(self):
        return self.__pwmVertical

    @pwmVertical.setter
    def pwmVertical(self, value):
        self.__pwmVertical = value

    @property
    def pwmHorizontal(self):
        return self.__pwmHorizontal

    @pwmHorizontal.setter
    def pwmHorizontal(self, value):
        self.__pwmHorizontal = value

    @property
    def pwmRotational(self):
        return self.__pwmRotational

    @pwmRotational.setter
    def pwmRotational(self, value):
        self.__pwmRotational = value

    @property
    def vacuumSensVerticalEndUp(self) -> bool:
        """The Vacuum Gripper sensor for vertical axis

        True if the arm is up at maximum position so that it touches the sensor"""
        return self.__vacuumSensVerticalEndUp

    @vacuumSensVerticalEndUp.setter
    def vacuumSensVerticalEndUp(self, value):
        self.__vacuumSensVerticalEndUp = value
        self.vertical_reset_helper.mark_for_reset_if(value and self.vacuumSensVerticalEncoderCounter != 0, self.vacuumSensVerticalEncoderCounter)

    @property
    def vacuumSensVerticalEncoderCounter(self):
        return self.__vacuumSensVerticalEncoderCounter

    @vacuumSensVerticalEncoderCounter.setter
    def vacuumSensVerticalEncoderCounter(self, value):
        self.__vacuumSensVerticalEncoderCounter = value

    @property
    def vacuumSensArmEndIn(self) -> bool:
        """The Vacuum Gripper sensor for the horizontal axis

        True if the arm is retracted at maximum position so that it touches the sensor"""
        return self.__vacuumSensArmEndIn

    @vacuumSensArmEndIn.setter
    def vacuumSensArmEndIn(self, value):
        self.__vacuumSensArmEndIn = value
        self.arm_reset_helper.mark_for_reset_if(value and self.vacuumSensArmEncoderCounter != 0, self.vacuumSensArmEncoderCounter)

    @property
    def vacuumSensArmEncoderCounter(self):
        return self.__vacuumSensArmEncoderCounter

    @vacuumSensArmEncoderCounter.setter
    def vacuumSensArmEncoderCounter(self, value):
        self.__vacuumSensArmEncoderCounter = value

    @property
    def vacuumSensRotEnd(self):
        """The Vacuum Gripper sensor for rotation

        True if the arm is rotated clockwise at maximum position so that it touches the sensor"""
        return self.__vacuumSensRotEnd

    @vacuumSensRotEnd.setter
    def vacuumSensRotEnd(self, value):
        self.__vacuumSensRotEnd = value
        self.rot_reset_helper.mark_for_reset_if(value and self.vacuumSensRotEncoderCounter != 0, self.vacuumSensRotEncoderCounter)

    @property
    def vacuumSensRotEncoderCounter(self):
        return self.__vacuumSensRotEncoderCounter

    @vacuumSensRotEncoderCounter.setter
    def vacuumSensRotEncoderCounter(self, value):
        self.__vacuumSensRotEncoderCounter = value

    @property
    def vacuumActArmOut(self):
        return self.__vacuumActArmOut

    @vacuumActArmOut.setter
    def vacuumActArmOut(self, value):
        self.__vacuumActArmOut = value

    @property
    def vacuumActArmIn(self):
        return self.__vacuumActArmIn

    @vacuumActArmIn.setter
    def vacuumActArmIn(self, value):
        self.__vacuumActArmIn = value

    @property
    def vacuumActVerticalDown(self):
        return self.__vacuumActVerticalDown

    @vacuumActVerticalDown.setter
    def vacuumActVerticalDown(self, value):
        self.__vacuumActVerticalDown = value

    @property
    def vacuumActVerticalUp(self):
        return self.__vacuumActVerticalUp

    @vacuumActVerticalUp.setter
    def vacuumActVerticalUp(self, value):
        self.__vacuumActVerticalUp = value

    @property
    def vacuumActRotRight(self):
        return self.__vacuumActRotRight

    @vacuumActRotRight.setter
    def vacuumActRotRight(self, value):
        self.__vacuumActRotRight = value

    @property
    def vacuumActRotLeft(self):
        return self.__vacuumActRotLeft

    @vacuumActRotLeft.setter
    def vacuumActRotLeft(self, value):
        self.__vacuumActRotLeft = value

    @property
    def vertical_reset_helper(self) -> ResetHelper:
        return self.__vertical_reset_helper

    @property
    def arm_reset_helper(self) -> ResetHelper:
        return self.__arm_reset_helper

    @property
    def rot_reset_helper(self) -> ResetHelper:
        return self.__rot_reset_helper

    def sensorStatusString(self) -> str:
        return f"CountVRH[{self.vacuumSensVerticalEncoderCounter}, {self.vacuumSensRotEncoderCounter}, {self.vacuumSensArmEncoderCounter}], " + \
               f"SensVRH[{shortBoolStr(self.vacuumSensVerticalEndUp)}, {shortBoolStr(self.vacuumSensRotEnd)}, {shortBoolStr(self.vacuumSensArmEndIn)}]"

    def actuatorStatusString(self) -> str:
        # noinspection SpellCheckingInspection
        return f"MoveVert[{shortBoolStr(self.vacuumActVerticalUp)}, {shortBoolStr(self.vacuumActVerticalDown)}], " + \
               f"MoveRot[{shortBoolStr(self.vacuumActRotRight)}, {shortBoolStr(self.vacuumActRotLeft)}], " + \
               f"MoveHor[{shortBoolStr(self.vacuumActArmOut)}, {shortBoolStr(self.vacuumActArmIn)}], " + \
               f"CompValv[{shortBoolStr(self.vacuumActCompressorOn)}, {shortBoolStr(self.vacuumActValve)}], " + \
               f"PWM_VHR[{self.pwmVertical}, {self.pwmHorizontal}, {self.pwmRotational}]"


    def inputStatus(self) -> Dict[str, Any]:
        return {
            "vacuumSensVerticalEncoderCounter": self.vacuumSensVerticalEncoderCounter,
            "vacuumSensRotEncoderCounter": self.vacuumSensRotEncoderCounter,
            "vacuumSensArmEncoderCounter": self.vacuumSensArmEncoderCounter,
            "vacuumSensVerticalEndUp": self.vacuumSensVerticalEndUp,
            "vacuumSensRotEnd": self.vacuumSensRotEnd,
            "vacuumSensArmEndIn": self.vacuumSensArmEndIn,
        }

    def outputStatus(self) -> Dict[str, Any]:
        return {
            "vacuumActVerticalUp": self.__vacuumActVerticalUp,
            "vacuumActVerticalDown": self.__vacuumActVerticalDown,
            "vacuumActRotRight": self.__vacuumActRotRight,
            "vacuumActRotLeft": self.__vacuumActRotLeft,
            "vacuumActArmOut": self.__vacuumActArmOut,
            "vacuumActArmIn": self.__vacuumActArmIn,
            "vacuumActCompressorOn": self.__vacuumActCompressorOn,
            "vacuumActValve": self.__vacuumActValve,
            "pwmVertical": self.__pwmVertical,
            "pwmHorizontal": self.__pwmHorizontal,
            "pwmRotational": self.__pwmRotational,
        }

    def internalStatus(self) -> Dict[str, Any]:
        return {
            "isExecuting": self.isExecuting,
        }

    @override
    @cycle_step_function()
    def goto_config_CycleStep(self, config: VacuumGripperConfig = VacuumGripperConfig()) -> CycleStepResult:
        res = CycleStepResult.done()

        # horizontal axis
        self.vacuumActArmIn = False
        self.vacuumActArmOut = False
        self.__axisArm.update(self.vacuumSensArmEndIn, self.vacuumSensArmEncoderCounter)
        feedback = self.__axisArm.aim_for(config.horizontal_axis_config)
        if error := feedback.error:
            self.stop_CycleStep()
            return error.as_abort()
        if not feedback.target_reached:
            self.vacuumActArmIn = self.__axisArm.outputminus
            self.vacuumActArmOut = self.__axisArm.outputplus
            self.pwmHorizontal = self.__axisArm.pwm_output
            res = CycleStepResult(CycleStepResultEnum.MUST_CONTINUE, "extending or retracting arm")

        # vertical axis
        self.vacuumActVerticalUp = False
        self.vacuumActVerticalDown = False
        self.__axisVertical.update(self.vacuumSensVerticalEndUp, self.vacuumSensVerticalEncoderCounter)
        feedback = self.__axisVertical.aim_for(config.vertical_axis_config)
        if error := feedback.error:
            self.stop_CycleStep()
            return error.as_abort()
        if not feedback.target_reached:
            self.vacuumActVerticalUp = self.__axisVertical.outputminus
            self.vacuumActVerticalDown = self.__axisVertical.outputplus
            self.pwmVertical = self.__axisVertical.pwm_output
            res = CycleStepResult(CycleStepResultEnum.MUST_CONTINUE, "moving down or up")

        # rotation
        self.vacuumActRotRight = False
        self.vacuumActRotLeft = False
        self.__axisRot.update(self.vacuumSensRotEnd, self.vacuumSensRotEncoderCounter)
        feedback = self.__axisRot.aim_for(config.rotation_axis_config)
        if error := feedback.error:
            self.stop_CycleStep()
            return error.as_abort()
        if not feedback.target_reached:
            self.vacuumActRotRight = self.__axisRot.outputminus
            self.vacuumActRotLeft = self.__axisRot.outputplus
            self.pwmRotational = self.__axisRot.pwm_output
            res = CycleStepResult(CycleStepResultEnum.MUST_CONTINUE, "rotating arm")

        # ensure movement is not blocked
        error = self.__monitor_axis_values()
        if error is not None:
            self.stop_CycleStep()
            self.__clear_axis_monitor_buffers()
            return error

        # vacuum valve
        self.vacuumActValve = config.gripper_active

        # activate compressor only if the valve is active
        self.vacuumActCompressorOn = self.vacuumActValve

        return res

    def __monitor_axis_values(self) -> CycleStepResult | None:
        """
        Monitors the movement of all axes and returns an error if the
        deviations are too high.
        :return: None if no error, otherwise a CycleStepResult with the error
        """
        if not self.isInitialized:
            # we only get zero values if we are not initialized, which would
            # cause mostly false high deviations.
            return None

        if self.__horizontal_axis_monitor.record_and_action_is_required(
            self.pwmHorizontal if self.vacuumActArmOut or self.vacuumActArmIn
            else 0):
            return CycleStepResult(CycleStepResultEnum.ABORTED_ERROR,
                                   "too many deviations on horizontal axis")
        if self.__vertical_axis_monitor.record_and_action_is_required(
            self.pwmVertical if self.vacuumActVerticalUp or
                                  self.vacuumActVerticalDown else 0):
            return CycleStepResult(CycleStepResultEnum.ABORTED_ERROR,
                                   "too many deviations on vertical axis")
        if self.__rotational_axis_monitor.record_and_action_is_required(
            self.pwmRotational if self.vacuumActRotLeft or
                                  self.vacuumActRotRight else 0):
            return CycleStepResult(CycleStepResultEnum.ABORTED_ERROR,
                                   "too many deviations on rotational axis")
        return None

    def resetHelper(self) -> bool:
        """ Returns whether the counters must be reset
        will return true only one time per mustReset request
        :return bool: True if self.mustReset
        """
        if self.mustReset:
            self.mustReset = False
            return True
        else:
            return False

    def __clear_axis_monitor_buffers(self):
        self.__horizontal_axis_monitor.monitor.clear()
        self.__vertical_axis_monitor.monitor.clear()
        self.__rotational_axis_monitor.monitor.clear()

    @override
    def on_command_started(self) -> None:
        # Each command is judged on its own movements: without this, the deviations recorded at the end of the
        # previous command (e.g. crawling at approach speed) still count, and its last measurement, taken while the
        # axis was moving, makes the first measurement of the new command look like a stalled axis.
        self.__clear_axis_monitor_buffers()

    ### ____________ Functions intended to be called in the exLoop function of the RevPiPyMachineController ________________

    # noinspection PyDeprecation
    @override
    @cycle_step_function()
    def stop_CycleStep(self) -> CycleStepResult:
        self.vacuumActArmOut = False
        self.vacuumActArmIn = False
        self.vacuumActVerticalDown = False
        self.vacuumActVerticalUp = False
        self.vacuumActRotRight = False
        self.vacuumActRotLeft = False
        self.vacuumActCompressorOn = False
        self.vacuumActValve = False

        self.__axisVertical.reset_direction(reason="stop cycle step")
        self.__axisArm.reset_direction(reason="stop cycle step")
        self.__axisRot.reset_direction(reason="stop cycle step")

        self.pwmHorizontal = self.parameters.pwm_standard_speed
        self.pwmRotational = self.parameters.pwm_standard_speed
        self.pwmVertical = self.parameters.pwm_standard_speed

        self.stop_runners()

        # since all movement is stopped, the go_to_config_CycleStep method is
        #  probably not called anmore thus we lose our track of time.
        # To avoid problems, we clear the buffers.
        self.__clear_axis_monitor_buffers()

        return CycleStepResult.done()

    def get_current_config(self) -> VacuumGripperConfig:
        """
        Get the config in which the gripper currently resides in
        :return: A VacuumGripperConfig describing the current state of the
         gripper
        """
        return VacuumGripperConfig(AxisConfig.to_counter_goal(
            self.vacuumSensVerticalEncoderCounter),
            AxisConfig.to_counter_goal(self.vacuumSensRotEncoderCounter),
            AxisConfig.to_counter_goal(self.vacuumSensArmEncoderCounter),
            self.vacuumActValve)

    @staticmethod
    def config_from_target_pos(target_position: Position) -> (
        VacuumGripperConfig):
        """
        Create a VacuumGripperConfig which transfers the gripper into the
        target position
        :param target_position: The desired position
        :return: A VacuumGripperConfig pointing to that target position
        """
        return VacuumGripperConfig(AxisConfig.to_counter_goal(
            target_position.vertical),
            AxisConfig.to_counter_goal(target_position.rot),
            AxisConfig.to_counter_goal(target_position.horizontal))

    ### ____________ Functions callable from orchestrator ________________
    #   function name must be lowercase and finish with '_Command' postfix (cf. RevPiPyMachineController)
    # they must return a lambda to a CycleStep function

    @protocol_command_function(description="Used to move the engines to a reference point.")
    def setup_Command(self) -> Runner:
        """
        Command to triggering a setup. Used to move the engines to a reference point (i.e., a point with a reference switch) so we can reset the counters or encoders

        :return: A Runner performing the setup
        """
        runner = self.create_runner()
        runner.then_run(self.reset_pwm_CycleStep, info="resetting pwm")

        # when performing a setup, we want to horizontally retract the arm first, to avoid collision with other machines
        config = self.get_current_config()
        config.horizontal_axis_config = AxisConfig.to_end_position()
        runner.then_goto(config, info="retracting arm")

        # now we want to move everything else into setup position
        config = VacuumGripperConfig()
        runner.then_goto(config, info="setup")

        # finally, we mark the setup as done
        def on_setup_finish():
            self.__is_initialized = True
            return CycleStepResult.done()

        runner.then_run(on_setup_finish, info="finishing")

        return runner

    @protocol_command_function(description="Moves the gripper to the position without changing the valve or compressor status.")
    def go_to_position_Command(self, targetPos: Position) -> Runner:
        """
        Command triggering a go_to_position action. I.e., it moves the gripper to the position without changing the valve or compressor status.
        It may trigger a setup first if the machine is not initialized

        :return: A Runner performing the command
        """
        runner = self.create_runner()
        if not self.isInitialized:
            runner.then_run_runner_from(self.setup_Command, info="setup")

        config = self.config_from_target_pos(targetPos)
        config.gripper_active = self.vacuumActValve
        runner.then_goto(config, info="moving to target position")

        return runner

    @protocol_command_function(description="Moves the arm to the specified position, but retracts the arm before")
    def retracted_go_to_position_Command(self, target_position: Position) -> Runner:
        """
        Moves the arm to the specified position, but retracts the arm before
        moving and extends it afterward if needed

        :param target_position: Where to go
        :return: A Runner performing the move
        """
        runner = self.create_runner()
        runner.then_run_runner_from(lambda: self.retract_arm_Command(), info="Retracting arm")
        runner.then_run_runner_from(lambda: self.ordered_go_to_Command(target_position, AxisBoolThreeD(vertical=True, horizontal=False, rot=True)), info="Move to position")
        return runner


    @protocol_command_function(description="Command triggering a move token action. I.e. it picks a token on the startPos and drop it on the endPos")
    def move_Command(self, startPos: Position, endPos: Position) -> Runner:
        """
        Command triggering a move token action. I.e., it picks a token on the startPos and drops it on the endPos

        :return: A Runner performing the command
        """
        runner = self.create_runner()

        logging.debug(f"moving from {startPos} to {endPos}")

        # pickup token
        runner.then_run_runner_from(lambda: self.pick_Command(startPos), info="pickup")

        # place token
        runner.then_run_runner_from(lambda: self.place_Command(endPos), info="place")

        return runner


    @protocol_command_function(description="Command triggering a pick token action. I.e. it moves the arm to the startPos and grips a token on that position")
    def pick_Command(self, startPos: Position) -> Runner:
        """
        Command triggering a pick token action. I.e., it moves the arm to the startPos and grips a token on that position

        :return: A Runner performing the action
        """
        runner = self.create_runner()
        hover_pos = Position(startPos.meaning, startPos.vertical - self.parameters.hover_offset, startPos.rot, startPos.horizontal)
        pressure_pos = Position(startPos.meaning, startPos.vertical + self.parameters.pressure_offset, startPos.rot, startPos.horizontal)

        # hover over payload
        runner.then_run_runner_from(lambda: self.retracted_go_to_position_Command(hover_pos), info="hover over payload")

        # touch payload
        runner.then_run_runner_from(lambda: self.go_to_position_Command(pressure_pos), info="preparing pickup")

        # pickup
        runner.then_run_runner_from(lambda: self.grip_Command(), info="grab payload")

        # move back to hover pos
        runner.then_run_runner_from(lambda: self.go_to_position_Command(hover_pos), info="lift payload")

        return runner


    @protocol_command_function(description="Command triggering a place token action. I.e. it moves the arm to the endPos and release the token on that position")
    def place_Command(self, endPos: Position) -> Runner:
        """
        Command triggering a place token action. I.e., it moves the arm to
        the endPos and releases the token on that position

        :return: A Runner performing the placement
        """
        runner = self.create_runner()
        hover_pos = Position(endPos.meaning, endPos.vertical - self.parameters.hover_offset, endPos.rot, endPos.horizontal)
        pressure_pos = Position(endPos.meaning, endPos.vertical + self.parameters.pressure_offset, endPos.rot, endPos.horizontal)

        # hover over end pos
        runner.then_run_runner_from(lambda: self.retracted_go_to_position_Command(hover_pos), info="hover over drop-off position")

        # move down
        runner.then_run_runner_from(lambda: self.go_to_position_Command(pressure_pos), info="preparing drop-off")

        # release token
        runner.then_run_runner_from(lambda: self.release_Command(), info="releasing")

        # move up again
        runner.then_run_runner_from(lambda: self.go_to_position_Command(hover_pos), info="retreat from drop-off position")

        return runner


    @protocol_command_function(description="Command activating the gripper without moving the arm.")
    def grip_Command(self) -> Runner:
        """
        Command activating the gripper without moving the arm.

        :return: A Runner performing the grab
        """
        config = self.get_current_config()
        config.gripper_active = True
        return self.create_runner().then_goto(config, and_stay_for=0.5, info="gripping")

    #@protocol_command_function(description="Command deactivating the gripper without moving the arm.")
    # def release_Command(self) -> Runner:
    def release_Command(self) -> Runner:
        """
        Command deactivating the gripper without moving the arm.

        :return: A Runner performing the release
        """
        config = self.get_current_config()
        config.gripper_active = False
        return self.create_runner().then_goto(config, info="releasing")

    @protocol_command_function(description="Command stopping all engines (incl. compressor).")
    def stop_Command(self) -> Callable[[], CycleStepResult]:
        return self.stop_CycleStep

    @protocol_command_function(description="Moves the Vacuum Gripper to the safe position if specified. Go to setup position otherwise.")
    def move_to_safe_position_Command(self) -> Runner:
        """
        Moves the Vacuum Gripper to the safe position if specified. Go to the setup position otherwise

        :return: A Runner performing the command
        """
        if self.parameters.vertical_safety_position is not None and self.parameters.rotational_safety_position is not None and self.parameters.horizontal_safety_position is not None:
            position = Position("END", self.parameters.vertical_safety_position, self.parameters.rotational_safety_position, self.parameters.horizontal_safety_position)
            return self.go_to_position_Command(position)
        else:
            return self.setup_Command()

    @protocol_command_function(description="Retract the arm of the vacuum gripper.")
    def retract_arm_Command(self) -> Runner:
        """
        Retract the arm of the vacuum gripper.

        :return: A Runner performing the command
        """
        config = self.get_current_config()
        config.horizontal_axis_config = AxisConfig.to_end_position()
        return self.create_runner().then_goto(config, info="retracting arm")

    @deprecated("Irritating name, use ordered_go_to_Command instead.")
    @protocol_command_function(description="Deprecated equivalent to the "
                                           "ordered_go_to_Command")
    def ordered_move_to_Command(self,
                                dest_pos: Position,
                                prioritized_dir: AxisBoolThreeD) -> Runner:
        """
        Deprecated equivalent to the ordered_go_to_Command.

        This function is deprecated and will be removed in the future. Use the
        ordered_go_to_Command instead.

        :param dest_pos: The destination position
        :param prioritized_dir: Which directions to prioritize
        :return: A Runner performing the command
        """
        logging.warning("You are using a deprecated version of the "
                        "ordered_go_to_Command. Please update your usages "
                        "since this function might be removed in the future.")
        return self.ordered_go_to_Command(dest_pos, prioritized_dir)

    @protocol_command_function(description="Go to the specified position, moving the prioritized axes first and then the others.")
    def ordered_go_to_Command(self, dest_pos: Position, prioritized_dir: AxisBoolThreeD) -> Runner:
        """
        Go to the specified position, moving the prioritized axes first and
        then the others.

        :return: A Runner performing the command
        """
        config = self.get_current_config()
        runner = self.create_runner()

        # Initialized if needed
        if not self.isInitialized:
            runner.then_run_runner_from(self.setup_Command, info="setup")
            # assume default config since that is where the gripper will be
            # after setup
            config = VacuumGripperConfig()

        # Move to the destination along the prioritized axis
        if prioritized_dir.horizontal:
            config.horizontal_axis_config = AxisConfig.to_counter_goal(
                dest_pos.horizontal)
        if prioritized_dir.vertical:
            config.vertical_axis_config = AxisConfig.to_counter_goal(
                dest_pos.vertical)
        if prioritized_dir.rot:
            config.rotation_axis_config = AxisConfig.to_counter_goal(
                dest_pos.rot)
        logging.debug(f"prioritizing according to {prioritized_dir}: {config}")
        runner.then_goto(config, info="Moving according to priority")

        # Move to destination along the remaining axis
        config = self.config_from_target_pos(dest_pos)
        config.gripper_active = self.vacuumActValve # copy other properties
        runner.then_goto(config, info="Moving to dest position")

        return runner
