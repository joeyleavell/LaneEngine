# The first error tables

2026-12-22, quality High, 1440 x 860, 1024 samples a pixel, 8 bounces, RX 7900 XTX. What the columns mean and the
means by scene: [eng.render.compare](../../eng/render/compare/README.md).

| View | Part | True light (nits) | Too bright (+) or dark (-) | Error | Error, of all light | FLIP | Worst at (px) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| Sponza night: Nave | All light | 0.0219 | -16.2% | 20.0% | 20.0% | 0.105 | 544, 288 (-7%) |
| Sponza night: Nave | Direct light and shadows | 0.0179 | 2.4% | 7.3% | 6.0% | 0.022 | 928, 288 (2%) |
| Sponza night: Nave | Diffuse bounce light (none) | 0.0034 | -98.0% | 98.0% | 15.1% | 0.045 | 288, 288 (-99%) |
| Sponza night: Nave | Reflections (none) | 0.0007 | -98.3% | 98.3% | 3.0% | 0.004 | 992, 352 (-99%) |
| Sponza night: Nave | Ambient occlusion | 0.8306 | -1.0% | 12.8% | - | - | 1184, 800 (48%) |
| Sponza night: Side aisle | All light | 0.0217 | -22.1% | 22.6% | 22.6% | 0.136 | 928, 160 (-24%) |
| Sponza night: Side aisle | Direct light and shadows | 0.0169 | -0.3% | 4.6% | 3.5% | 0.015 | 1056, 224 (2%) |
| Sponza night: Side aisle | Diffuse bounce light (none) | 0.0040 | -98.4% | 98.4% | 18.1% | 0.053 | 608, 480 (-99%) |
| Sponza night: Side aisle | Reflections (none) | 0.0008 | -98.5% | 98.5% | 3.8% | 0.003 | 352, 32 (-99%) |
| Sponza night: Side aisle | Ambient occlusion | 0.8408 | 2.1% | 12.9% | - | - | 1376, 800 (75%) |
| Sponza night: Under the arches | All light | 0.0473 | -8.0% | 12.0% | 12.0% | 0.112 | 1312, 416 (-3%) |
| Sponza night: Under the arches | Direct light and shadows | 0.0429 | 1.4% | 6.2% | 5.6% | 0.039 | 1184, 480 (18%) |
| Sponza night: Under the arches | Diffuse bounce light (none) | 0.0034 | -98.7% | 98.7% | 7.1% | 0.047 | 288, 224 (-100%) |
| Sponza night: Under the arches | Reflections (none) | 0.0010 | -98.8% | 98.8% | 2.2% | 0.008 | 1056, 480 (-100%) |
| Sponza night: Under the arches | Ambient occlusion | 0.7829 | 2.7% | 15.4% | - | - | 160, 32 (-45%) |
| Sponza night: Gallery | All light | 0.0218 | -14.7% | 15.2% | 15.2% | 0.102 | 672, 736 (-12%) |
| Sponza night: Gallery | Direct light and shadows | 0.0184 | 0.4% | 2.9% | 2.5% | 0.012 | 608, 288 (0%) |
| Sponza night: Gallery | Diffuse bounce light (none) | 0.0028 | -97.2% | 97.2% | 12.6% | 0.031 | 1376, 288 (-98%) |
| Sponza night: Gallery | Reflections (none) | 0.0005 | -97.5% | 97.5% | 2.4% | 0.001 | 1120, 672 (-99%) |
| Sponza night: Gallery | Ambient occlusion | 0.8634 | 1.3% | 10.7% | - | - | 1184, 800 (44%) |
| Sponza night: From above | All light | 0.0132 | -17.6% | 20.7% | 20.7% | 0.061 | 864, 608 (-9%) |
| Sponza night: From above | Direct light and shadows | 0.0106 | 1.2% | 7.7% | 6.2% | 0.012 | 864, 544 (3%) |
| Sponza night: From above | Diffuse bounce light (none) | 0.0021 | -96.1% | 96.3% | 15.1% | 0.023 | 864, 608 (-99%) |
| Sponza night: From above | Reflections (none) | 0.0005 | -97.2% | 97.3% | 3.4% | 0.002 | 864, 608 (-100%) |
| Sponza night: From above | Ambient occlusion | 0.7448 | 21.8% | 27.2% | - | - | 1376, 800 (379%) |
| Breach: Yard from the start | All light | 0.0962 | -4.7% | 7.8% | 7.8% | 0.082 | 672, 352 (14%) |
| Breach: Yard from the start | Direct light and shadows | 0.0886 | 1.3% | 2.9% | 2.6% | 0.014 | 672, 352 (32%) |
| Breach: Yard from the start | Diffuse bounce light (none) | 0.0057 | -85.2% | 85.8% | 5.0% | 0.046 | 672, 352 (-99%) |
| Breach: Yard from the start | Reflections (none) | 0.0010 | -89.2% | 89.3% | 0.9% | 0.006 | 672, 352 (-99%) |
| Breach: Yard from the start | Ambient occlusion | 0.9299 | -0.7% | 6.7% | - | - | 1376, 352 (-7%) |
| Breach: Under the balcony | All light | 0.0077 | -7.7% | 15.2% | 15.2% | 0.013 | 1312, 288 (-8%) |
| Breach: Under the balcony | Direct light and shadows | 0.0061 | 1.3% | 4.3% | 3.5% | 0.003 | 992, 288 (3%) |
| Breach: Under the balcony | Diffuse bounce light (none) | 0.0013 | -43.2% | 71.7% | 12.0% | 0.005 | 1312, 288 (-96%) |
| Breach: Under the balcony | Reflections (none) | 0.0002 | -55.8% | 73.2% | 1.9% | 0.000 | 1312, 288 (-98%) |
| Breach: Under the balcony | Ambient occlusion | 0.8530 | 0.8% | 9.9% | - | - | 288, 32 (48%) |
| Breach: Lamp on the wall | All light | 0.0259 | -13.0% | 14.3% | 14.3% | 0.058 | 672, 224 (-7%) |
| Breach: Lamp on the wall | Direct light and shadows | 0.0209 | 0.7% | 3.3% | 2.7% | 0.010 | 672, 224 (1%) |
| Breach: Lamp on the wall | Diffuse bounce light (none) | 0.0037 | -78.2% | 79.1% | 11.4% | 0.022 | 672, 224 (-98%) |
| Breach: Lamp on the wall | Reflections (none) | 0.0007 | -85.5% | 85.7% | 2.2% | 0.002 | 672, 224 (-99%) |
| Breach: Lamp on the wall | Ambient occlusion | 0.9001 | 2.4% | 6.3% | - | - | 32, 544 (34%) |
| Breach: From the balcony | All light | 0.0205 | -8.7% | 11.0% | 11.0% | 0.038 | 224, 288 (-10%) |
| Breach: From the balcony | Direct light and shadows | 0.0176 | 1.0% | 3.5% | 3.0% | 0.009 | 224, 288 (-2%) |
| Breach: From the balcony | Diffuse bounce light (none) | 0.0023 | -65.0% | 67.5% | 7.7% | 0.011 | 224, 288 (-97%) |
| Breach: From the balcony | Reflections (none) | 0.0005 | -80.5% | 81.0% | 2.1% | 0.002 | 224, 288 (-98%) |
| Breach: From the balcony | Ambient occlusion | 0.9110 | 0.1% | 7.1% | - | - | 1376, 352 (-25%) |
| Breach: Crates | All light | 0.0231 | -5.6% | 12.2% | 12.2% | 0.044 | 1248, 160 (-8%) |
| Breach: Crates | Direct light and shadows | 0.0197 | 4.5% | 8.0% | 6.8% | 0.024 | 1248, 160 (0%) |
| Breach: Crates | Diffuse bounce light (none) | 0.0025 | -70.5% | 72.6% | 7.8% | 0.011 | 1248, 160 (-99%) |
| Breach: Crates | Reflections (none) | 0.0005 | -80.7% | 81.6% | 1.9% | 0.002 | 1248, 160 (-99%) |
| Breach: Crates | Ambient occlusion | 0.8013 | 2.6% | 10.4% | - | - | 480, 800 (48%) |
| Light Lab: Aisle | All light | 0.1000 | -14.2% | 17.9% | 17.9% | 0.104 | 672, 224 (49%) |
| Light Lab: Aisle | Direct light and shadows | 0.0325 | 4.1% | 5.9% | 1.9% | 0.006 | 672, 224 (219%) |
| Light Lab: Aisle | Diffuse bounce light (screen) | 0.0137 | -64.6% | 65.7% | 9.0% | 0.063 | 928, 288 (-79%) |
| Light Lab: Aisle | Reflections (screen) | 0.0134 | -49.4% | 55.7% | 7.4% | 0.052 | 736, 288 (-60%) |
| Light Lab: Aisle | Ambient occlusion | 0.9300 | -1.3% | 6.9% | - | - | 672, 288 (-6%) |
| Light Lab: Left wall | All light | 0.1194 | -20.2% | 24.0% | 24.0% | 0.144 | 608, 224 (138%) |
| Light Lab: Left wall | Direct light and shadows | 0.0442 | 1.4% | 7.2% | 2.7% | 0.007 | 608, 224 (669%) |
| Light Lab: Left wall | Diffuse bounce light (screen) | 0.0219 | -73.4% | 73.7% | 13.5% | 0.110 | 224, 288 (-89%) |
| Light Lab: Left wall | Reflections (screen) | 0.0151 | -57.5% | 64.7% | 8.2% | 0.065 | 544, 288 (-73%) |
| Light Lab: Left wall | Ambient occlusion | 0.9463 | 0.1% | 8.1% | - | - | 608, 288 (-13%) |
| Light Lab: Low | All light | 0.1448 | -30.8% | 33.8% | 33.8% | 0.162 | 544, 224 (-76%) |
| Light Lab: Low | Direct light and shadows | 0.0537 | -29.8% | 36.7% | 13.6% | 0.006 | 544, 224 (-76%) |
| Light Lab: Low | Diffuse bounce light (screen) | 0.0160 | -84.7% | 84.9% | 9.4% | 0.089 | 32, 160 (-97%) |
| Light Lab: Low | Reflections (screen) | 0.0261 | -57.8% | 61.5% | 11.1% | 0.099 | 480, 288 (-91%) |
| Light Lab: Low | Ambient occlusion | 0.9511 | 0.4% | 8.4% | - | - | 544, 224 (-4%) |
| Light Lab: Halo | All light | 0.2054 | -27.7% | 33.6% | 33.6% | 0.284 | 672, 224 (107%) |
| Light Lab: Halo | Direct light and shadows | 0.0679 | 5.5% | 11.1% | 3.7% | 0.008 | 672, 224 (133%) |
| Light Lab: Halo | Diffuse bounce light (screen) | 0.0529 | -78.0% | 78.0% | 20.1% | 0.246 | 1120, 224 (-65%) |
| Light Lab: Halo | Reflections (screen) | 0.0258 | -74.6% | 80.4% | 10.1% | 0.120 | 288, 480 (-85%) |
| Light Lab: Halo | Ambient occlusion | 0.9027 | 1.1% | 14.9% | - | - | 736, 288 (-7%) |
| Light Lab: Right wall | All light | 0.1837 | -22.0% | 25.2% | 25.2% | 0.181 | 800, 224 (-72%) |
| Light Lab: Right wall | Direct light and shadows | 0.0527 | -9.2% | 19.5% | 5.6% | 0.008 | 800, 224 (-89%) |
| Light Lab: Right wall | Diffuse bounce light (screen) | 0.0266 | -87.3% | 87.4% | 12.7% | 0.141 | 1376, 416 (-96%) |
| Light Lab: Right wall | Reflections (screen) | 0.0212 | -58.2% | 62.9% | 7.3% | 0.084 | 928, 288 (-92%) |
| Light Lab: Right wall | Ambient occlusion | 0.9451 | 0.8% | 9.1% | - | - | 928, 288 (-23%) |
| Sponza night, GI on: Nave | All light | 0.0219 | -5.2% | 12.0% | 12.0% | 0.061 | 544, 288 (-3%) |
| Sponza night, GI on: Nave | Direct light and shadows | 0.0179 | 2.3% | 7.3% | 6.0% | 0.022 | 928, 288 (2%) |
| Sponza night, GI on: Nave | Diffuse bounce light (voxel) | 0.0034 | -36.7% | 44.2% | 6.8% | 0.031 | 1056, 288 (18%) |
| Sponza night, GI on: Nave | Reflections (screen) | 0.0007 | -47.0% | 54.8% | 1.7% | 0.004 | 992, 352 (-51%) |
| Sponza night, GI on: Nave | Ambient occlusion | 0.8306 | -1.0% | 12.8% | - | - | 1184, 800 (48%) |
| Sponza night, GI on: Side aisle | All light | 0.0217 | -6.8% | 8.9% | 8.9% | 0.060 | 928, 160 (-16%) |
| Sponza night, GI on: Side aisle | Direct light and shadows | 0.0169 | -0.3% | 4.6% | 3.5% | 0.015 | 1056, 224 (2%) |
| Sponza night, GI on: Side aisle | Diffuse bounce light (voxel) | 0.0040 | -28.5% | 31.4% | 5.8% | 0.029 | 1248, 800 (-91%) |
| Sponza night, GI on: Side aisle | Reflections (screen) | 0.0008 | -35.6% | 39.4% | 1.5% | 0.002 | 1056, 608 (-86%) |
| Sponza night, GI on: Side aisle | Ambient occlusion | 0.8408 | 2.1% | 12.9% | - | - | 1376, 800 (75%) |
| Sponza night, GI on: Under the arches | All light | 0.0473 | -1.5% | 8.7% | 8.7% | 0.072 | 1184, 480 (14%) |
| Sponza night, GI on: Under the arches | Direct light and shadows | 0.0429 | 1.4% | 6.2% | 5.6% | 0.039 | 1184, 480 (18%) |
| Sponza night, GI on: Under the arches | Diffuse bounce light (voxel) | 0.0034 | -25.2% | 49.7% | 3.6% | 0.033 | 416, 288 (111%) |
| Sponza night, GI on: Under the arches | Reflections (screen) | 0.0010 | -43.1% | 65.0% | 1.4% | 0.008 | 352, 288 (42%) |
| Sponza night, GI on: Under the arches | Ambient occlusion | 0.7829 | 2.7% | 15.4% | - | - | 160, 32 (-45%) |
| Sponza night, GI on: Gallery | All light | 0.0218 | -2.4% | 5.0% | 5.0% | 0.032 | 608, 288 (-1%) |
| Sponza night, GI on: Gallery | Direct light and shadows | 0.0184 | 0.3% | 2.9% | 2.5% | 0.012 | 608, 288 (0%) |
| Sponza night, GI on: Gallery | Diffuse bounce light (voxel) | 0.0028 | -15.8% | 23.5% | 3.0% | 0.013 | 1056, 800 (-56%) |
| Sponza night, GI on: Gallery | Reflections (screen) | 0.0005 | -27.4% | 34.6% | 0.9% | 0.001 | 1120, 416 (-58%) |
| Sponza night, GI on: Gallery | Ambient occlusion | 0.8634 | 1.3% | 10.7% | - | - | 1184, 800 (44%) |
| Sponza night, GI on: From above | All light | 0.0132 | -4.4% | 11.6% | 11.6% | 0.031 | 864, 544 (5%) |
| Sponza night, GI on: From above | Direct light and shadows | 0.0106 | 1.1% | 7.7% | 6.2% | 0.012 | 864, 544 (3%) |
| Sponza night, GI on: From above | Diffuse bounce light (voxel) | 0.0021 | -25.8% | 38.9% | 6.1% | 0.015 | 864, 608 (-31%) |
| Sponza night, GI on: From above | Reflections (screen) | 0.0005 | -37.3% | 50.6% | 1.8% | 0.002 | 864, 608 (-38%) |
| Sponza night, GI on: From above | Ambient occlusion | 0.7448 | 21.8% | 27.2% | - | - | 1376, 800 (379%) |
| Breach, GI on: Yard from the start | All light | 0.0962 | 9.1% | 13.7% | 13.7% | 0.094 | 672, 352 (15%) |
| Breach, GI on: Yard from the start | Direct light and shadows | 0.0886 | 1.3% | 2.9% | 2.6% | 0.015 | 672, 352 (32%) |
| Breach, GI on: Yard from the start | Diffuse bounce light (voxel) | 0.0057 | 128.2% | 188.2% | 11.1% | 0.104 | 672, 352 (-91%) |
| Breach, GI on: Yard from the start | Reflections (screen) | 0.0010 | 36.1% | 112.9% | 1.2% | 0.008 | 672, 352 (-63%) |
| Breach, GI on: Yard from the start | Ambient occlusion | 0.9299 | -0.7% | 6.7% | - | - | 1376, 352 (-7%) |
| Breach, GI on: Under the balcony | All light | 0.0077 | 1.3% | 11.7% | 11.7% | 0.010 | 1312, 288 (-4%) |
| Breach, GI on: Under the balcony | Direct light and shadows | 0.0061 | 1.2% | 4.3% | 3.5% | 0.003 | 992, 288 (3%) |
| Breach, GI on: Under the balcony | Diffuse bounce light (voxel) | 0.0013 | 5.1% | 49.6% | 8.3% | 0.004 | 1312, 288 (-47%) |
| Breach, GI on: Under the balcony | Reflections (screen) | 0.0002 | -21.6% | 54.0% | 1.4% | 0.000 | 1312, 288 (-69%) |
| Breach, GI on: Under the balcony | Ambient occlusion | 0.8530 | 0.8% | 9.9% | - | - | 288, 32 (48%) |
| Breach, GI on: Lamp on the wall | All light | 0.0259 | 1.3% | 8.8% | 8.8% | 0.031 | 672, 224 (1%) |
| Breach, GI on: Lamp on the wall | Direct light and shadows | 0.0209 | 0.6% | 3.4% | 2.7% | 0.010 | 672, 224 (1%) |
| Breach, GI on: Lamp on the wall | Diffuse bounce light (voxel) | 0.0037 | 10.3% | 44.3% | 6.4% | 0.017 | 672, 224 (20%) |
| Breach, GI on: Lamp on the wall | Reflections (screen) | 0.0007 | -25.7% | 49.7% | 1.3% | 0.002 | 672, 224 (-50%) |
| Breach, GI on: Lamp on the wall | Ambient occlusion | 0.9001 | 2.4% | 6.3% | - | - | 32, 544 (34%) |
| Breach, GI on: From the balcony | All light | 0.0205 | 1.6% | 9.7% | 9.7% | 0.027 | 224, 288 (-8%) |
| Breach, GI on: From the balcony | Direct light and shadows | 0.0176 | 0.9% | 3.6% | 3.0% | 0.009 | 224, 288 (-2%) |
| Breach, GI on: From the balcony | Diffuse bounce light (voxel) | 0.0023 | 13.6% | 57.1% | 6.5% | 0.012 | 224, 288 (-71%) |
| Breach, GI on: From the balcony | Reflections (screen) | 0.0005 | -26.0% | 59.7% | 1.6% | 0.002 | 224, 288 (-78%) |
| Breach, GI on: From the balcony | Ambient occlusion | 0.9110 | 0.1% | 7.1% | - | - | 1376, 352 (-25%) |
| Breach, GI on: Crates | All light | 0.0231 | 3.0% | 10.8% | 10.8% | 0.039 | 1248, 160 (-3%) |
| Breach, GI on: Crates | Direct light and shadows | 0.0197 | 4.4% | 8.0% | 6.8% | 0.024 | 1248, 160 (0%) |
| Breach, GI on: Crates | Diffuse bounce light (voxel) | 0.0025 | 1.1% | 47.6% | 5.1% | 0.010 | 1248, 160 (-36%) |
| Breach, GI on: Crates | Reflections (screen) | 0.0005 | -39.0% | 56.3% | 1.3% | 0.002 | 1248, 160 (-65%) |
| Breach, GI on: Crates | Ambient occlusion | 0.8013 | 2.6% | 10.4% | - | - | 480, 800 (48%) |
| Light Lab, GI on: Aisle | All light | 0.1000 | 13.6% | 23.0% | 23.0% | 0.120 | 672, 224 (74%) |
| Light Lab, GI on: Aisle | Direct light and shadows | 0.0325 | 4.0% | 6.0% | 2.0% | 0.006 | 672, 224 (219%) |
| Light Lab, GI on: Aisle | Diffuse bounce light (voxel) | 0.0137 | 99.5% | 118.5% | 16.3% | 0.103 | 416, 224 (95%) |
| Light Lab, GI on: Aisle | Reflections (screen) | 0.0134 | -10.3% | 47.9% | 6.4% | 0.046 | 736, 288 (-37%) |
| Light Lab, GI on: Aisle | Ambient occlusion | 0.9300 | -1.3% | 6.9% | - | - | 672, 288 (-6%) |
| Light Lab, GI on: Left wall | All light | 0.1194 | 12.0% | 26.1% | 26.1% | 0.154 | 608, 224 (158%) |
| Light Lab, GI on: Left wall | Direct light and shadows | 0.0442 | 1.3% | 7.3% | 2.7% | 0.007 | 608, 224 (668%) |
| Light Lab, GI on: Left wall | Diffuse bounce light (voxel) | 0.0219 | 79.4% | 100.3% | 18.4% | 0.141 | 160, 160 (132%) |
| Light Lab, GI on: Left wall | Reflections (screen) | 0.0151 | -24.2% | 54.2% | 6.8% | 0.056 | 544, 288 (-55%) |
| Light Lab, GI on: Left wall | Ambient occlusion | 0.9463 | 0.1% | 8.1% | - | - | 608, 288 (-13%) |
| Light Lab, GI on: Low | All light | 0.1448 | -8.5% | 31.4% | 31.4% | 0.143 | 544, 224 (-76%) |
| Light Lab, GI on: Low | Direct light and shadows | 0.0537 | -29.8% | 36.8% | 13.6% | 0.007 | 544, 224 (-76%) |
| Light Lab, GI on: Low | Diffuse bounce light (voxel) | 0.0160 | 77.9% | 95.4% | 10.5% | 0.098 | 736, 288 (30%) |
| Light Lab, GI on: Low | Reflections (screen) | 0.0261 | -33.7% | 51.1% | 9.2% | 0.083 | 480, 288 (-87%) |
| Light Lab, GI on: Low | Ambient occlusion | 0.9511 | 0.4% | 8.4% | - | - | 544, 224 (-4%) |
| Light Lab, GI on: Halo | All light | 0.2054 | 11.6% | 30.9% | 30.9% | 0.228 | 672, 224 (112%) |
| Light Lab, GI on: Halo | Direct light and shadows | 0.0679 | 5.4% | 11.2% | 3.7% | 0.010 | 672, 224 (133%) |
| Light Lab, GI on: Halo | Diffuse bounce light (voxel) | 0.0529 | 60.3% | 77.7% | 20.0% | 0.188 | 928, 352 (38%) |
| Light Lab, GI on: Halo | Reflections (screen) | 0.0258 | -45.9% | 68.5% | 8.6% | 0.108 | 288, 480 (-79%) |
| Light Lab, GI on: Halo | Ambient occlusion | 0.9027 | 1.1% | 14.9% | - | - | 736, 288 (-7%) |
| Light Lab, GI on: Right wall | All light | 0.1837 | 6.2% | 23.5% | 23.5% | 0.163 | 800, 224 (-67%) |
| Light Lab, GI on: Right wall | Direct light and shadows | 0.0527 | -9.2% | 19.5% | 5.6% | 0.008 | 800, 224 (-89%) |
| Light Lab, GI on: Right wall | Diffuse bounce light (voxel) | 0.0266 | 81.1% | 94.2% | 13.6% | 0.142 | 736, 288 (82%) |
| Light Lab, GI on: Right wall | Reflections (screen) | 0.0212 | -24.8% | 51.3% | 5.9% | 0.071 | 928, 288 (-86%) |
| Light Lab, GI on: Right wall | Ambient occlusion | 0.9451 | 0.8% | 9.1% | - | - | 928, 288 (-23%) |
| Sponza day, GI on: Nave | All light | 108.9301 | -5.4% | 17.6% | 17.6% | 0.021 | 608, 416 (-2%) |
| Sponza day, GI on: Nave | Direct light and shadows | 88.3351 | 3.0% | 12.3% | 10.0% | 0.009 | 608, 416 (1%) |
| Sponza day, GI on: Nave | Diffuse bounce light (voxel) | 14.7743 | -37.4% | 49.1% | 6.7% | 0.012 | 608, 416 (-38%) |
| Sponza day, GI on: Nave | Reflections (screen) | 5.8207 | -52.2% | 62.9% | 3.4% | 0.004 | 544, 416 (-54%) |
| Sponza day, GI on: Nave | Ambient occlusion | 0.8306 | -1.0% | 12.8% | - | - | 1184, 800 (48%) |
| Sponza day, GI on: Side aisle | All light | 10.1854 | -40.3% | 57.5% | 57.5% | 0.005 | 1056, 96 (5%) |
| Sponza day, GI on: Side aisle | Direct light and shadows | 3.4755 | 28.5% | 35.2% | 12.0% | 0.001 | 1056, 96 (6%) |
| Sponza day, GI on: Side aisle | Diffuse bounce light (voxel) | 5.5948 | -75.2% | 80.6% | 44.3% | 0.004 | 928, 160 (-86%) |
| Sponza day, GI on: Side aisle | Reflections (screen) | 1.1151 | -79.8% | 84.0% | 9.2% | 0.000 | 992, 32 (-52%) |
| Sponza day, GI on: Side aisle | Ambient occlusion | 0.8408 | 2.1% | 12.9% | - | - | 1376, 800 (75%) |
| Sponza day, GI on: Under the arches | All light | 572.0592 | -7.1% | 14.1% | 14.1% | 0.110 | 800, 672 (-1%) |
| Sponza day, GI on: Under the arches | Direct light and shadows | 473.1241 | 1.4% | 8.6% | 7.1% | 0.037 | 864, 672 (0%) |
| Sponza day, GI on: Under the arches | Diffuse bounce light (voxel) | 73.8649 | -46.8% | 51.9% | 6.7% | 0.077 | 96, 800 (-78%) |
| Sponza day, GI on: Under the arches | Reflections (screen) | 25.0702 | -49.5% | 62.3% | 2.7% | 0.024 | 608, 800 (-62%) |
| Sponza day, GI on: Under the arches | Ambient occlusion | 0.7829 | 2.7% | 15.4% | - | - | 160, 32 (-45%) |
| Sponza day, GI on: Gallery | All light | 39.9679 | -11.4% | 22.5% | 22.5% | 0.012 | 928, 416 (-6%) |
| Sponza day, GI on: Gallery | Direct light and shadows | 23.0164 | 5.2% | 11.6% | 6.7% | 0.002 | 928, 416 (-2%) |
| Sponza day, GI on: Gallery | Diffuse bounce light (voxel) | 13.3487 | -31.9% | 45.1% | 15.1% | 0.008 | 1120, 416 (-53%) |
| Sponza day, GI on: Gallery | Reflections (screen) | 3.6027 | -42.1% | 54.6% | 4.9% | 0.002 | 928, 416 (-85%) |
| Sponza day, GI on: Gallery | Ambient occlusion | 0.8634 | 1.3% | 10.7% | - | - | 1184, 800 (44%) |
| Sponza day, GI on: From above | All light | 1632.9772 | -4.2% | 7.1% | 7.1% | 0.074 | 1248, 800 (-11%) |
| Sponza day, GI on: From above | Direct light and shadows | 1490.5262 | -1.0% | 3.8% | 3.5% | 0.028 | 1312, 800 (-8%) |
| Sponza day, GI on: From above | Diffuse bounce light (voxel) | 121.4099 | -36.2% | 45.5% | 3.4% | 0.111 | 1248, 800 (-59%) |
| Sponza day, GI on: From above | Reflections (screen) | 21.0411 | -45.8% | 55.9% | 0.7% | 0.019 | 864, 608 (-84%) |
| Sponza day, GI on: From above | Ambient occlusion | 0.7448 | 21.8% | 27.2% | - | - | 1376, 800 (379%) |
| Light Lab, rays: Aisle | All light | 0.1000 | 15.9% | 22.8% | 22.8% | 0.119 | 672, 224 (75%) |
| Light Lab, rays: Aisle | Direct light and shadows | 0.0325 | 4.0% | 6.0% | 2.0% | 0.006 | 672, 224 (219%) |
| Light Lab, rays: Aisle | Diffuse bounce light (voxel) | 0.0137 | 99.4% | 118.5% | 16.3% | 0.103 | 416, 224 (95%) |
| Light Lab, rays: Aisle | Reflections (rays) | 0.0134 | 7.2% | 44.3% | 5.9% | 0.043 | 736, 288 (11%) |
| Light Lab, rays: Aisle | Ambient occlusion | 0.9300 | -1.3% | 6.9% | - | - | 672, 288 (-6%) |
| Light Lab, rays: Left wall | All light | 0.1194 | 14.7% | 25.4% | 25.4% | 0.148 | 608, 224 (161%) |
| Light Lab, rays: Left wall | Direct light and shadows | 0.0442 | 1.3% | 7.3% | 2.7% | 0.007 | 608, 224 (669%) |
| Light Lab, rays: Left wall | Diffuse bounce light (voxel) | 0.0219 | 79.3% | 100.2% | 18.4% | 0.141 | 160, 160 (132%) |
| Light Lab, rays: Left wall | Reflections (rays) | 0.0151 | -2.1% | 46.3% | 5.8% | 0.048 | 608, 480 (-71%) |
| Light Lab, rays: Left wall | Ambient occlusion | 0.9463 | 0.1% | 8.1% | - | - | 608, 288 (-13%) |
| Light Lab, rays: Low | All light | 0.1448 | -3.3% | 29.7% | 29.7% | 0.130 | 544, 224 (-75%) |
| Light Lab, rays: Low | Direct light and shadows | 0.0537 | -29.8% | 36.8% | 13.6% | 0.007 | 544, 224 (-76%) |
| Light Lab, rays: Low | Diffuse bounce light (voxel) | 0.0160 | 77.9% | 95.4% | 10.5% | 0.098 | 736, 288 (30%) |
| Light Lab, rays: Low | Reflections (rays) | 0.0261 | -4.4% | 38.5% | 6.9% | 0.063 | 544, 544 (-86%) |
| Light Lab, rays: Low | Ambient occlusion | 0.9511 | 0.4% | 8.4% | - | - | 544, 224 (-4%) |
| Light Lab, rays: Halo | All light | 0.2054 | 16.3% | 29.6% | 29.6% | 0.210 | 672, 224 (113%) |
| Light Lab, rays: Halo | Direct light and shadows | 0.0679 | 5.4% | 11.2% | 3.7% | 0.010 | 672, 224 (133%) |
| Light Lab, rays: Halo | Diffuse bounce light (voxel) | 0.0529 | 60.3% | 77.7% | 20.0% | 0.188 | 928, 352 (38%) |
| Light Lab, rays: Halo | Reflections (rays) | 0.0258 | -8.4% | 55.0% | 6.9% | 0.087 | 672, 672 (-86%) |
| Light Lab, rays: Halo | Ambient occlusion | 0.9027 | 1.1% | 14.9% | - | - | 736, 288 (-7%) |
| Light Lab, rays: Right wall | All light | 0.1837 | 9.9% | 22.5% | 22.5% | 0.157 | 800, 224 (-67%) |
| Light Lab, rays: Right wall | Direct light and shadows | 0.0527 | -9.2% | 19.5% | 5.6% | 0.008 | 800, 224 (-89%) |
| Light Lab, rays: Right wall | Diffuse bounce light (voxel) | 0.0266 | 81.1% | 94.2% | 13.6% | 0.142 | 736, 288 (82%) |
| Light Lab, rays: Right wall | Reflections (rays) | 0.0212 | 6.8% | 38.1% | 4.4% | 0.058 | 928, 288 (13%) |
| Light Lab, rays: Right wall | Ambient occlusion | 0.9451 | 0.8% | 9.1% | - | - | 928, 288 (-23%) |
