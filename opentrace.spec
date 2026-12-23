parts = []
for script, name in (("main.py", "OPENTRACE"), ("launcher.py", "OPENTRACE_Launcher")):
    a = Analysis([script], hiddenimports=["sqlalchemy.dialects.sqlite"])
    exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name=name,
              console=False, upx=False, icon="installer/opentrace.ico")
    parts += [exe, a.binaries, a.datas]
COLLECT(*parts, name="OPENTRACE")
