import os,tempfile
os.environ['QT_QPA_PLATFORM']='offscreen'
with tempfile.TemporaryDirectory() as td:
    os.environ['LOCALAPPDATA']=td
    from PySide6.QtWidgets import QApplication
    from app import App
    app=QApplication([])
    window=App()
    window.show()
    import hashlib
    from runtime import asset_path
    assert hashlib.sha256(asset_path('bridge-hero.webp').read_bytes()).hexdigest()=='580932ab7f451864f0db9ddf7498c69f26becd4ec9a2c5ef68c46be899cffa1c'
    assert not window.wave.hero_art.isNull(), 'Bundled reference artwork failed to load'
    from PySide6.QtGui import QIcon
    assert not QIcon(str(asset_path('bridge-logo.svg'))).isNull()
    assert len(QIcon(str(asset_path('bridge.ico'))).availableSizes())>=5
    assert window.history.empty.isHidden()==False
    from PySide6.QtGui import QImage,QPainter
    from PySide6.QtCore import QRectF,Qt
    from design import paint_shell
    image=QImage(480,320,QImage.Format.Format_ARGB32_Premultiplied)
    for theme in ('dark','light'):
        image.fill(Qt.GlobalColor.transparent);p=QPainter(image);paint_shell(p,QRectF(0,0,480,320),theme);p.end()
        assert image.pixelColor(240,160).alpha()==255
        assert image.pixelColor(5,160).alpha()==255
        assert image.pixelColor(0,0).alpha()==0
    from pathlib import Path
    shots=Path('ui-preview');shots.mkdir(exist_ok=True)
    from PySide6.QtTest import QTest
    QTest.qWait(300);window.grab().save(str(shots/'01-voice.png'))
    assert window.grab().toImage().pixelColor(230,90).alpha()==255
    assert not window.device.isVisible()
    assert window.application.isVisible()
    window.history.add_entry('14:28:07','Can we play tonight?','Сыграем сегодня вечером?','en','ru')
    window.history.add_entry('14:28:21','Sure, I will be online.','Конечно, я буду онлайн.','en','ru')
    window.latency_chart.append(125);window.latency_chart.append(110);window.latency_chart.append(132)
    QTest.qWait(100);window.grab().save(str(shots/'01b-dialog-test.png'))
    window.history.clear()
    assert not window.history.empty.isHidden()
    assert window.history.tail.isHidden()
    window.resize(1100,730);QTest.qWait(200);window.grab().save(str(shots/'01c-compact.png'))
    window.resize(1320,830)
    window.navigate(2)
    QTest.qWait(260)
    app.processEvents()
    assert window.device.setting_row.isVisible()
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
    window.toggle_theme();window.tabs.setCurrentIndex(3);QTest.qWait(300);window.grab().save(str(shots/'02-subtitles.png'))
    window.tabs.setCurrentIndex(2);QTest.qWait(300);window.grab().save(str(shots/'03-settings.png'))
    window.toggle_theme();window.tabs.setCurrentIndex(0);QTest.qWait(300);window.grab().save(str(shots/'04-light.png'))
    window.close()
