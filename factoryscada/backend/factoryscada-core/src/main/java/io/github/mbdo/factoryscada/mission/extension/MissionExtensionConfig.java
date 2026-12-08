package io.github.mbdo.factoryscada.mission.extension;

import io.github.mbdo.factoryscada.core.AbstractMachine;

import java.util.List;
import java.util.Map;

/**
 * Mission extension provided by an application to the FactorySCADA core: the machine missions it can run,
 * the global (factory) missions combining them, and how they are bound to the configured machines.
 * When the application defines no such bean, the core uses {@link EmptyMissionExtensionConfig}.
 */
public interface MissionExtensionConfig {
    List<MachineMission> getMachineMissions();

    List<FactoryMissionExtension> getFactoryMissions();

    /**
     * The missions each machine can run: its nominal mission and its alternatives (e.g. when another machine fails).
     * A machine runs at most one of them at a time.
     *
     * @return one binding per machine, keyed by the machine logical name
     */
    default List<MachineMissionBinding> getMachineMissionBindings() {
        return List.of();
    }

    /**
     * list the logical Names of the Machines handled by this mission configuration
     * physical machine name can be then retrieved later via the {@link io.github.mbdo.factoryscada.service.MachineNameMappingService}
     * @return a list of machine logical names
     */
    List<String> missionMachinesLogicalNames();

    void bindMachines(Map<String, AbstractMachine> machines);

    MissionExtensionConfig withMachineMapping(Map<String, AbstractMachine> machines);

    /**
     * Runs the action while no mission processes an event, e.g. to stop or swap several missions consistently.
     *
     * @param action the action to run
     */
    default void runAtomically(Runnable action) {
        action.run();
    }
}
