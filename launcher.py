import subprocess, sys
from PySide6.QtWidgets import QApplication, QProgressDialog
from opentrace import boot

def main():
    app = QApplication(sys.argv)
    bar = QProgressDialog("", "Отмена", 0, len(boot.STEPS))
    bar.setWindowTitle("OPENTRACE Launcher")
    bar.setStyleSheet("QWidget{background:#111827;color:#e5e7eb;min-width:320px}")
    bar.setMinimumDuration(0)
    try:
        for i, (label, step) in enumerate(boot.STEPS):
            bar.setLabelText(label)
            bar.setValue(i)
            app.processEvents()
            if bar.wasCanceled():
                return 0
            step()
        subprocess.Popen([str(boot.APP / "OPENTRACE.exe")])
        return 0
    except Exception as e:
        bar.close()
        boot.show_error(e)
        return 1

sys.exit(main())
