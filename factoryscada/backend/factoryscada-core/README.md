# factoryscada-core

Reusable FactorySCADA core, used by every FactorySCADA application (see the [backend README](../README.md)):
machines and their commands, PLC socket protocol, MQTT, YAML DSL missions, dynamic missions,
REST and WebSocket (STOMP) API, and the generated API documentation (`docgen`).

The mission extension SPI (package `io.github.mbdo.factoryscada.mission.extension`) lets an application plug in
its own missions: `MachineMission`, `MissionExtensionConfig`, `FactoryMissionExtension`, `MachineMissionBinding`.
Without a `MissionExtensionConfig` bean, the core uses `EmptyMissionExtensionConfig`.

This module must not depend on the SysML mission tooling: the `checkNoSysmlMissionDependency` task, run by `check`,
fails if a `fr.inria.mbdo.mission` artifact is on its runtime classpath.
SysML missions are plugged in through [factoryscada-sysml-mission-support](../factoryscada-sysml-mission-support).
