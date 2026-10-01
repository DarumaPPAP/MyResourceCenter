# Unity CoreCLR Migration

> Mono→CoreCLRをRuntime差替えではなく、AppDomain→AssemblyLoadContext、Fast Enter Play Mode、GC、BCL、Lifecycle、Debugger、P/Invokeの互換性移行として管理する。

- Knowledge ID: `architecture.coreclr_migration`
- Evidence maturity: **High**
- Context: Roadmap subject to change
- Primary resources: `RES-20260724-004`

---
## Source-derived facts

- 資料RoadmapではUnity 6.6/6.7からCoreCLR Editor/Desktop Player、Unity 7へ向け.NET 10/IL2CPP modernizationを示すが、Safe Harbor対象で変更可能性がある。
- Code ReloadはAppDomain全破棄からAssemblyLoadContextの協調Unloadへ変わり、外部強参照、GCHandle、Thread stackがUser ALC unloadを阻害する。
- Fast Enter Play Modeは6.6で既定有効、7で常時化予定とされ、Static stateの明示Cleanupが必要。
- .NET 10移行では削除API、BinaryFormatter、Static初期化順、Encoding、P/Invoke、Assembly.Location/Load等の差分が挙げられる。
- Lifecycle APIとしてAutoStaticsCleanup、OnCodeInitializing/Deinitializing、OnCodeLoaded/Unloading等が紹介される。

## Migration surfaces

| 領域 | 監査 | 対策 |
| --- | --- | --- |
| Static state | FEPM/Reload後に残る値・Event・Cache。 | Lifecycle属性と明示Reset。 |
| Reflection/Assembly | AppDomain、Location、Load API。 | 対応APIへ移行、Plugin検証。 |
| Serialization | BinaryFormatter、BCL挙動、Encoding。 | 安全なSerializerとMigration。 |
| Native | Mono固有P/Invoke、Debugger、Profiler。 | Platform別Smoke Test。 |
| Unload | 外部参照、GCHandle、Thread。 | Leak detectorとCleanup hook。 |

## Migration contract

- CoreCLR専用Branch/ProjectでAPI scan、Compile、Editor Reload、Player buildを段階化。
- Package、Native Plugin、Hot reload、Code generation、Test runnerを一覧化。
- Fast Enter Play Mode前提でStatic initializationとDomain Reload依存を排除。
- Roadmap記載を確定Release仕様として扱わない。

## Failure signatures

### Code Reloadが終わらない

User ALCへの外部参照、Pinned GCHandle、Thread stackを確認。

### Playごとに状態が増える

Static Event、Singleton、Cache、No cleanupを確認。

### Playerだけ失敗

BCL、P/Invoke、Reflection、IL2CPP/.NET差、Native Pluginを確認。

## Validation

Compile、複数回Code Reload、FEPM反復、Editor restart、Desktop Player、Save data互換、Native plugin、Memory leakをMigration matrixで管理する。

## Primary resource

RES-20260724-004
