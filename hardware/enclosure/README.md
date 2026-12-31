# Pod enclosure (concept)

A small two-part plastic pod holds the PCB and battery. It clicks into a soft TPU
cradle that is sewn into the mask, and lifts out for charging and washing the mask.

- **Pod**: 52 × 30 × 8.4 mm, plus a 3.5 mm sensor dome on the eye side. The top shell
  and bottom tray join with a tongue and groove and four snap bumps.
- **Eye side**: the IR sensor (QRE1113) and two cue LEDs sit under an IR-pass window
  in the dome. The dome reaches through the mask into the left eye cup.
- **Holding it in**: four 6 × 2 mm magnets in the pod and four in the cradle, plus a
  bead on the cradle that snaps into a groove around the pod.
- **Charging**: USB-C on the end of the pod. The cradle covers it while the mask is worn.
- **Board assumed**: ESP32-PICO-MINI-02 (same pins as the v3 firmware), 150 mAh 402025
  LiPo, LiPo charger, top button, amber charge LED with a light pipe.

## Files

- `build_models.py` builds everything. All dimensions are constants at the top.
- `out/pod_top.stl`, `out/pod_bottom.stl`, `out/pod_window.stl`, `out/mask_cradle.stl`
  are the printable parts.
- `out/dreamcatcher_concept.glb` is the coloured assembly (pod, electronics, cradle, mask).
- `viewer/` is the interactive 3D viewer page. `viewer/model.json` is the same assembly
  as glTF.

```sh
pip install manifold3d trimesh numpy
python build_models.py
cp out/dreamcatcher_concept.gltf viewer/model.json
```

## Open questions

- Sensor to eyelid distance should end up roughly 4 to 7 mm. Check it on a real face
  and change `DOME_H` if needed (the firmware README says 3 to 6 mm works best).
- The weight (about 14 g) sits over one eye. If that feels lopsided, the battery could
  move to a matching dummy pod over the other eye.
