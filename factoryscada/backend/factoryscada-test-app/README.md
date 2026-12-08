# factoryscada-test-app

FactorySCADA application with all the core features plus the `ren_mission_01` missions, generated from the SysML
models of [missions-design-models](../../../sysml-mission-generator/missions-design-models) by the
`sysml-mission-generator-gradle-plugin` (configured in [build.gradle](build.gradle)).
It is used for integration testing, and as an example of setup application.

```sh
./gradlew :factoryscada-test-app:bootRun
```

- Generated code: `build/generated/sources/sysml/main/java`, package `fr.inria.mbdo.mission.extensions.ren_mission_01`.
- Mission extension implementation (adapters, actions, `RenMissionExtensionConfig`):
  [ren_mission_01_impl](src/main/java/fr/inria/mbdo/mission/extensions/ren_mission_01_impl).

See the [backend README](../README.md) for the build, the configuration and Docker.
