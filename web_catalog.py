import json
from learning_games import PICTURES
from PySide6.QtCore import QObject,Signal,Slot,Property,QUrl,Qt
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineProfile,QWebEngineSettings
from PySide6.QtWebChannel import QWebChannel
from web_journey import LocalResources,LocalPage,UI

class CatalogPage(LocalPage):
    def acceptNavigationRequest(self,url,kind,main):
        from pathlib import Path
        return url.isLocalFile() and Path(url.toLocalFile()).resolve()==UI/'catalog.html'

class CatalogBridge(QObject):
    activated=Signal(int)
    def __init__(self,rows,child,letter,reduced,parent):
        super().__init__(parent);self.ids={int(r['id']) for r in rows}
        self.payload={'child':child,'letter':letter or '', 'reduced':reduced,'items':[
            {key:r.get(key,'') for key in ('id','word','letter','emoji','level','title','kind')} for r in rows]}
        for row in self.payload['items']:
            row['emoji']=row['emoji'] or PICTURES.get(row['word'].casefold(),'')
    @Property(str,constant=True)
    def state(self):return json.dumps(self.payload,ensure_ascii=False)
    @Slot(int)
    def launch(self,index):
        if index in self.ids:self.activated.emit(index)

class WebCatalog(QWidget):
    activated=Signal(int)
    def __init__(self,rows,child=False,letter=None,reduced=False,parent=None):
        super().__init__(parent);self.ready=False;self.setMinimumSize(480,520)
        self.bridge=CatalogBridge(rows,child,letter,reduced,self);self.bridge.activated.connect(self.activated)
        box=QVBoxLayout(self);box.setContentsMargins(0,0,0,0);box.setSpacing(0)
        self.view=QWebEngineView(self);self.view.setContextMenuPolicy(Qt.NoContextMenu)
        self.view.setAccessibleName('Суретті сөздер кітапханасы')
        self.profile=QWebEngineProfile(self);self.interceptor=LocalResources(self.profile);self.profile.setUrlRequestInterceptor(self.interceptor)
        self.profile.downloadRequested.connect(lambda d:d.cancel())
        self.page=CatalogPage(self.profile,self.view);self.page.errors=[]
        self.page.settings().setAttribute(QWebEngineSettings.LocalContentCanAccessRemoteUrls,False)
        self.page.settings().setAttribute(QWebEngineSettings.JavascriptCanOpenWindows,False)
        self.channel=QWebChannel(self.page);self.channel.registerObject('catalog',self.bridge);self.page.setWebChannel(self.channel)
        self.view.setPage(self.page);box.addWidget(self.view,1)
        self.notice=QLabel('Сөздер ашылып жатыр…');box.addWidget(self.notice)
        self.view.loadFinished.connect(self.loaded);self.view.setUrl(QUrl.fromLocalFile(str(UI/'catalog.html')))
    def loaded(self,ok):
        self.ready=bool(ok);self.notice.setVisible(not ok)
        if not ok:self.notice.setText('Кітапхана ашылмады. Қосымшаны қайта ашыңыз.')
    def set_reduced(self,value):
        self.bridge.payload['reduced']=bool(value)
        self.page.runJavaScript('document.body.classList.toggle("reduced",'+('true' if value else 'false')+')')
