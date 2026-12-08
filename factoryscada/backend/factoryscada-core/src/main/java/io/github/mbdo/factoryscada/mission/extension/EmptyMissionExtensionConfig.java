package io.github.mbdo.factoryscada.mission.extension;

import io.github.mbdo.factoryscada.core.AbstractMachine;

import java.util.List;
import java.util.Map;

/**
 * Mission extension configuration used when the application provides no {@link MissionExtensionConfig} bean:
 * no mission, no machine.
 */
public class EmptyMissionExtensionConfig implements MissionExtensionConfig {

    @Override
    public List<MachineMission> getMachineMissions() {
        return List.of();
    }

    @Override
    public List<FactoryMissionExtension> getFactoryMissions() {
        return List.of();
    }

    @Override
    public List<String> missionMachinesLogicalNames() {
        return List.of();
    }

    @Override
    public void bindMachines(Map<String, AbstractMachine> machines) {
        // no machine to bind
    }

    @Override
    public MissionExtensionConfig withMachineMapping(Map<String, AbstractMachine> machines) {
        return this;
    }
}
