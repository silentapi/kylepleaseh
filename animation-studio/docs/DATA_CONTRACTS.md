# Proposed versioned data contracts
Use strict Pydantic models, reject unknown keys and unresolved references, safe YAML loader, canonical JSON with sorted keys. Schema version on every root object. Validate finite numeric values, units (meters, degrees in authoring; radians internally), coordinate convention (Blender Z up; choose and document forward axis), unique IDs, asset version pins, frame bounds and channel conflicts. No executable expressions in YAML. Migrations explicit and non-destructive.

```yaml
schema_version: 1
id: production_0001
fps: 30
resolution: [1080, 1920]
seed: 42
world: independent
actors:
  - id: actor_a
    asset: block_person@1.0.0
    state: {counter: 0}
    attachments:
      - {type: floating_text, anchor: above_head, bind: state.counter, face_camera: true}
```
Storyboard: premise, logline, script, cast, locations, shot IDs, dramatic purpose, estimated duration, dialogue speaker/text, camera intent, storyboard image path. Compiled shot: ID, global start frame, duration, environment version, actor transforms, initial state, actions, camera, lights, audio references, events. Example:
```yaml
shot_id: shot_003
start_frame: 90
duration_frames: 150
actions:
  - {actor: actor_a, action: walk_to, target: marker_a, start: 0, duration: 60}
events:
  - id: event_a
    frame: 90
    effects:
      - {type: increment_state, actor: actor_a, key: counter, amount: 1}
      - {type: play_sound, asset: effect_a@1.0.0}
camera: {framing: medium, target: actor_a, movement: push_in}
```
Frames in shot actions/events are local; compiler maps to global. Validate event at boundary, no duplicate increments, counter state persists across cuts. State effects are typed operations, not arbitrary eval. Actor IDs unique per production; assets immutable versioned IDs. Asset manifest: ID/version/category/tags/source URL/license/attribution/acquisition date/hash/units/bounds/orientation/attachments/dependencies/thumbnail/validation report. Voice manifest: provider/model/voice ID/settings/text hash/audio hash/alignment/version/cost approval ID. Approval: type, production, revision, artifact digest, operator identity, timestamp, approved scope; trusted store. Render manifest: frame index/path/hash/dimensions/profile/scene hash. CLI JSON results: status, operation, artifact paths, warnings, errors, next action; nonzero exit on failure. Define JSON schemas and sample fixtures before compiler implementation.
