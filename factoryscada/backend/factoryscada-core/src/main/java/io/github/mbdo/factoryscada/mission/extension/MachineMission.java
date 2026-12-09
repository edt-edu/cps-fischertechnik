package io.github.mbdo.factoryscada.mission.extension;

import java.util.List;
import java.util.function.Consumer;

/**
 * A mission run by one machine (or one software zone), as seen by the FactorySCADA core: the mission extension
 * services start, stop and swap missions through this interface, independently of how the mission is implemented
 * (e.g. generated from SysML models by the sysml-mission-generator, see the factoryscada-sysml-mission-support
 * module).
 */
public interface MachineMission {

    /**
     * @return the unique name of the mission
     */
    String getName();

    /**
     * @return a short human-readable description, shown in the UI
     */
    String getDescription();

    /**
     * @return the ids of the machines (or zones) involved in the mission
     */
    List<String> getMachineIds();

    /**
     * start the mission from its initial state
     */
    void start();

    /**
     * start the mission directly in the given state, without running its entry action: used to migrate a machine
     * from another mission once its state was reconciled with that state.
     *
     * @param stateName name of the state to start in
     * @throws IllegalArgumentException if the mission has no such state
     */
    void startAt(String stateName);

    /**
     * gracefully stop the ongoing commands and the mission
     */
    void stop();

    /**
     * @return true between {@link #start()} (or {@link #startAt(String)}) and {@link #stop()}
     */
    boolean isRunning();

    /**
     * @return the name of the active state, or null when the mission is not running
     */
    String getActiveStateName();

    /**
     * @return the names of the states of the mission
     */
    List<String> getStateNames();

    /**
     * @return a graphviz (.dot) representation of the mission state machine
     */
    String getDotGraph();

    /**
     * @return true while the mission waits for the result of a command sent to a machine
     */
    boolean isAwaitingCommandResult();

    /**
     * @param listener receives each log entry of the mission
     */
    void setLogListener(Consumer<String> listener);
}
