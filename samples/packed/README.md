# Packed material instances

Open [Packed.lproject](Packed.lproject) and allow the shader library to build.
From left to right you should see blue glaze, polished copper and pale matte chalk.
All three spheres use [Finish](src/shaders/Finish.lane). Its eight bytes hold two
binary16 values and three normalized 10-bit color channels with two spare bits.

1. Expand Finish in Shaders. Check the two half fields at bits 0 and 16 and the color fields at 0, 10 and 20 in the second word.
2. Open Copper in Content. Change Roughness and check that the highlight broadens while Metallic stays at 1. The neighboring spheres should stay unchanged.
3. Change Green, save and reopen. Check both other channels and both half fields. Compare [Copper.lmat](assets/Copper.lmat) with the values in the editor.
4. For a performance comparison duplicate many spheres and compare the G-buffer pass at a fixed camera and quality against an equivalent five-float layout. Record active bytes and GPU timings separately.

The shader reads packed bits explicitly. The two half values occupy four bytes total.
The unpack helper returns two full-precision floats for arithmetic.
