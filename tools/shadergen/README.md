# shadergen

From the LaneEngine root, build the tool once, then use it to create a shader or refresh the registration of a project. The argument is the directory holding the project.

```powershell
lane build --target shadergen
lane-out/shadergen/shadergen.exe C:/Games/Example surface Water
lane-out/shadergen/shadergen.exe C:/Games/Example
lane build C:/Games/Example
```

Creation accepts `surface`, `post`, `hdr`, `volume` or `cloud`, followed by a Lane identifier. Missing domain and name mean synchronize only. See [shader metadata](../../eng/shadergen/README.md) for the file ownership rules and editor workflow.
