# Mission Extension Implementation (ren_mission_01)

## Overview

This package connects the missions generated from the SysML models (package
`fr.inria.mbdo.mission.extensions.ren_mission_01`, produced in `build/generated/sources/sysml/main/java`
by the `sysml-mission-generator-gradle-plugin`) to the machines of the FactorySCADA core.

## Architecture

```mermaid
flowchart TB
    frontend["Frontend<br/>REST /api/mission-extension<br/>STOMP /app/mission-extension/*"]

    subgraph core["factoryscada-core"]
        controllers["MissionExtension{Rest,Ws}Controller"]
        services["MissionExtensionService<br/>ReplanningService<br/><i>mission lifecycle: start / stop / swap</i>"]
        spi[["SPI: MissionExtensionConfig, MachineMission"]]
        factoryscada["FactoryScada"]
        machines["core machines<br/>(commands, command feedback)"]
        mqtt["MQTT measurements"]
    end

    subgraph support["factoryscada-sysml-mission-support"]
        base["AbstractSysmlMissionExtensionConfig"]
        wrapper["SysmlMachineMission"]
    end

    subgraph app["factoryscada-test-app"]
        config["RenMissionExtensionConfig<br/>(this package, Spring @Configuration)"]
        adapters["adapters/*AdapterImpl"]
        actions["adapters/actions/*ActionsImpl"]
        subgraph generated["generated from SysML (ren_mission_01)"]
            missions["#lt;Mission#gt; classes"]
            abstractAdapters["Abstract#lt;Machine#gt;Adapter"]
            actionItfs["#lt;Mission#gt;Actions interfaces"]
        end
    end

    frontend --> controllers --> services --> spi
    factoryscada -- "withMachineMapping / bindMachines" --> spi
    base -. implements .-> spi
    wrapper -. implements .-> spi
    config -- extends --> base
    base -- "wraps missions in" --> wrapper
    wrapper -- delegates to --> missions
    config -- "builds" --> adapters & actions & missions
    adapters -- extends --> abstractAdapters
    actions -. implements .-> actionItfs
    missions --> abstractAdapters
    missions --> actionItfs
    adapters -- "send commands" --> machines
    machines -- "command feedback" --> adapters
    mqtt -- "sensor values" --> adapters
```

## Lifecycle

1. `FactoryScada` (core) calls `withMachineMapping(machines)` when it starts: `RenMissionExtensionConfig` maps the
   logical machine names (`REN_MISSION_01/*`, see `machineNameMappings` in `configuration.yml`) to the configured
   machines, creates one adapter per machine (plus the software zones `ZoneCB` and `ZoneMPS`), then the missions and
   the global missions (`NominalProduction`, `CBFailureProduction`).
2. Once the Spring context is ready, `FactoryScada` calls `bindMachines(machines)`: each adapter is bound to its real
   machine and receives its command feedback.

## Components

- **Machine adapters** (`adapters/*AdapterImpl`): extend the generated `Abstract<Machine>Adapter` classes. They send
  the mission commands to the real machine, update the machine attributes from the MQTT measurements, and publish the
  generated `*CommandSuccessEventMessage` events when a command is done, which advances the missions.
- **Mission actions** (`adapters/actions/*ActionsImpl`): implement the custom transition actions declared by the
  generated `<Mission>Actions` interfaces (e.g. notifying a zone).
- **`RenMissionExtensionConfig`**: also declares which missions each machine can run (`getMachineMissionBindings()`).

## Adding New Missions

1. Model the mission in the SysML models (`sysml-mission-generator/missions-design-models`) and, for a new file,
   add it to `sysmlGenerator.inputFiles` in `factoryscada-test-app/build.gradle`.
2. Implement its generated `<Mission>Actions` interface in `adapters/actions`, and a `<Mission>Guards` class if the
   mission uses transition guards.
3. Create the mission in `RenMissionExtensionConfig.buildMachineMissions()`.
4. Add its name to the relevant `MachineMissionBinding`, and optionally to a global mission in
   `buildFactoryMissions()`.
