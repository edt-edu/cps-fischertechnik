# factoryscada-sysml-mission-support

Plugs the missions generated from SysML models by the [sysml-mission-generator](../../../sysml-mission-generator)
into the FactorySCADA core (package `io.github.mbdo.factoryscada.mission.sysml`):

- `SysmlMachineMission` adapts a generated mission (an `AbstractMissionStrategy` of `sysml-mission-runtime`)
  to the core `MachineMission` interface;
- `AbstractSysmlMissionExtensionConfig` is the base class of the mission extension configuration of an application:
  it exposes the generated missions to the core and runs atomic operations under the lock of the runtime.

It brings `factoryscada-core` and `sysml-mission-runtime` to the applications.
See [Creating a Setup Application](../README.md#creating-a-setup-application).
