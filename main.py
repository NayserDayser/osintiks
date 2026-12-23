import sys

def main():
    selftest = "--selftest" in sys.argv
    try:
        from PySide6.QtWidgets import QApplication, QMessageBox
        from opentrace import boot
        app = QApplication(sys.argv)
        app.setApplicationName("OPENTRACE")
        warnings = [w for _, step in boot.STEPS if (w := step())]
        from opentrace.ui.main_window import MainWindow
        window = MainWindow()
        if selftest:
            return 0
        sys.excepthook = lambda t, e, tb: boot.show_error(e)
        window.show()
        for w in warnings:
            QMessageBox.warning(window, "OPENTRACE", w)
        return app.exec()
    except Exception as e:
        if not selftest:
            from opentrace import boot
            boot.show_error(e)
        return 1

if __name__ == "__main__":
    sys.exit(main())
