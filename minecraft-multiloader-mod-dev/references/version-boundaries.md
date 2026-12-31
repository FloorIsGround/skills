# Version and loader boundaries (1.21.4 → 26.3)

**[verified]** means built and smoke-tested in game by the Beeings port (2026-11-19).
**[research]** means sourced only. Names are Mojang's. Newest names live in source; older targets
get them through Stonecutter string swaps or `//? if` blocks.

## Builds used (2026-11-19)

| MC | Fabric API | NeoForge | Forge (EventBus) | Java |
|---|---|---|---|---|
| 1.21.4 | 0.119.4+1.21.4 | 21.4.161 | 54.1.22 (EventBus 6, no validator) | 21 |
| 1.21.8 | 0.136.1+1.21.8 | 21.8.57 | 58.1.26 (EventBus 7, validator 7.0.1) | 21 |
| 1.21.11 | 0.141.6+1.21.11 | 21.11.48 | 61.2.5 (EventBus 7, validator 7.0.5) | 21 |
| 26.3 | 0.166.2+26.3 | 26.3.0.113 | 66.1.9 (EventBus 7, validator 7.0.6) | 25 |

Tooling: Gradle 9.9.1 on JDK 25, Stonecutter 0.10, loom-back-compat 0.4.3 (Loom 1.19.x),
ModDevGradle 2.0.148, ForgeGradle 7.0.40, Fabric Loader 0.20.1.

## Vanilla changes that hit Beeings

| From | Change | Seam | Tag |
|---|---|---|---|
| 1.21.6 | Save data uses `ValueOutput`/`ValueInput`; before that it was `CompoundTag` (`addAdditionalSaveData` signature) | `//? if >=1.21.6` in the mixin | verified |
| 1.21.9 | Entity rendering uses `submit(state, PoseStack, SubmitNodeCollector, CameraRenderState)` plus `queue.submitText(...)`; before that `render(state, PoseStack, MultiBufferSource, light)` plus `Font.drawInBatch` / `drawInBatch8xOutline`, with the camera from `getEntityRenderDispatcher().cameraOrientation()` | two methods behind `//? if >=1.21.9` | verified |
| 1.21.11 | `ResourceLocation` → `Identifier`; `Bee` moves to `world.entity.animal.bee`; persistent anger uses `EntityReference` plus `setTimeToRemainAngry(long)` / `TAG_ANGER_END_TIME` instead of a UUID plus `setRemainingPersistentAngerTime(int)` / `TAG_ANGER_TIME` | swaps plus `compat/Anger` | verified |
| ≤1.21.4 and 26.3 | No `flowers` **item** tag; check `BlockItem` → `BlockTags.FLOWERS` | `compat/Flowers` | verified |
| 26.3 | `renderer.state.CameraRenderState` → `renderer.state.level.CameraRenderState`; `LightTexture.lightCoordsWithEmission` → `util.LightCoordsUtil`; `Level.getDayTime()` → `getDefaultClockTime()`; `options.hideGui` → `gui.hud.isHidden()`; `BlockPos.withinManhattan(p,x,y,z)` → `withinBoxByManhattanDistance`; `PoseStack.mulPose(Quaternionf)` → `rotate(Quaternionfc)`; `Item.getName()` needs the stack (`getName(stack)` works on every version) | swaps, conditioned `>=26.3` (26.1/26.2 not checked) | verified |

## Loader changes

| Loader | Change | Tag |
|---|---|---|
| Fabric 26.1+ | `PayloadTypeRegistry.playS2C/playC2S` → `clientboundPlay/serverboundPlay`; `ServerTickEvents.END_WORLD_TICK` → `END_LEVEL_TICK` | verified |
| NeoForge <1.21.8 | No `RegisterClientPayloadHandlersEvent`: register the client handler inside `playToClient(type, codec, handler)`, and keep client classes out of the lambda's signature | verified (1.21.4) |
| NeoForge 26.3 | `LivingDamageEvent.Post.getNewDamage()` → `getInflictedDamage()`; `BlockEvent.BreakEvent` → `event.level.block.BreakBlockEvent` | verified |
| NeoForge, Forge | Payload channels are registered once at mod init, so channel presence can't say "enabled on this server". Have the server **send** an announcement payload per connection when enabled (Beeings: `hello` from the server tick) and key client state to the connection object | verified (all 12 targets) |
| Forge 1.21.11 | `TickEvent.ClientTickEvent.Post` (a singleton record event) reached our listener only once, whether annotated or added on `BUS`. Drive client ticks from a `Minecraft.tick` TAIL mixin instead, which also works on every loader | verified |
| Forge 1.21.4 | EventBus 6: `MinecraftForge.EVENT_BUS.addListener((Type e) -> ...)`; `@Mod.EventBusSubscriber(bus = Bus.MOD)` for `FMLClientSetupEvent`; `net.minecraftforge.eventbus.api.SubscribeEvent` | verified |
| Forge 1.21.8+ | EventBus 7: `Event.BUS.addListener(...)`; one `@Mod.EventBusSubscriber(value = Dist.CLIENT)` class for mod and game events; `eventbus.api.listener.SubscribeEvent`; `eventbus-validator` annotation processor | verified |
| Forge cancellable buses | `addListener(e -> voidCall())` is ambiguous (Consumer vs Predicate): use block bodies `e -> { ...; }` | verified |
| Forge 1.21.8 | `TickEvent.LevelTickEvent.level` is a field; it is `level()` from 1.21.11 | verified |
| Forge all | Optional channels: `ChannelBuilder.named(id).optional().payloadChannel().play().clientbound().addMain(type, codec, handler)`; check `channel.isRemotePresent(connection)`; send with `channel.send(payload, connection)`; set `displayTest = "IGNORE_ALL_VERSION"` in `mods.toml` | verified |
| Forge all | `LivingDamageEvent` fires before health drops (amount after armour); `BlockEvent.BreakEvent` fires before the break. Fine as "after" signals for reactions | verified |

## Sources

- Fabric mappings migration: https://docs.fabricmc.net/develop/porting/mappings/
- Fabric 26.1 notes: https://fabricmc.net/2026/03/14/261.html
- Stonecutter template: https://github.com/stonecutter-versioning/stonecutter-template-multiloader
- Forge MDKs: `https://maven.minecraftforge.net/net/minecraftforge/forge/<mc>-<forge>/forge-<mc>-<forge>-mdk.zip`
