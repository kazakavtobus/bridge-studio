import os,tempfile
os.environ['QT_QPA_PLATFORM']='offscreen'
with tempfile.TemporaryDirectory() as td:
    os.environ['LOCALAPPDATA']=td
    from PySide6.QtWidgets import QApplication
    from app import App
    app=QApplication([])
    window=App()
    window.show()
    window.tabs.setCurrentIndex(2)
    app.processEvents()
    assert not hasattr(window,'whisper')
    assert not hasattr(window,'model')
    window.threshold.setValue(.015)
    assert abs(window.threshold.value()-.015)<1e-8
    window.tabs.setCurrentIndex(3)
    window.subtitle_style.setCurrentIndex(window.subtitle_style.findData('outline'))
    window.position.setCurrentIndex(window.position.findData('center'))
    window.subtitle_opacity.setValue(0)
    assert window.subtitle_opacity.value()==0
    window.gpu.setChecked(False)
    window.display('Hello','Привет','TEST')
    window.overlay.hide()
    window.toggle_theme()
    app.processEvents()
    window.close()
