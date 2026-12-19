# Development

# Development

```bash
pip install -e ".[dev]"
pytest
```

Tests need no Windows or Bryce: they build small synthetic scene files and simulate the
screen. The bridge harness tests run on Linux with `clang` when `BRYCE3D_INSTALL` is set.
A few extra tests use your own copy if you set `BRYCE3D_INSTALL` (the Bryce folder),
`BRYCE3D_SAMPLE_SCENE` (a `.br3` saved by Bryce) or `BRYCE3D_CD_SCENES` (a folder holding
the scenes from the Bryce CD, against which the movement between keys is checked).
