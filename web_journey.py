"""Local HTML/CSS scenes hosted inside the existing desktop application."""
import json
from pathlib import Path
from PySide6.QtCore import QObject,Property,Signal,Slot,QUrl,Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QSizePolicy
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEnginePage,QWebEngineProfile,QWebEngineSettings,QWebEngineUrlRequestInterceptor
from PySide6.QtWebChannel import QWebChannel

ROOT=Path(__file__).resolve().parent
UI=ROOT/'assets'/'desktop'
ART=ROOT/'assets'/'scenes'
NAMES_CHILD=['Үй','Орман','Жеміс бағы','Аспан','Мектеп','Саяхат']
NAMES_ADULT=['Кафе','Дүкен','Бағыт','Танысу','Жұмыс','Қоңырау','Сапар','Қонақ','Саябақ','Кітапхана']


class LocalResources(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self,info):
        url=info.requestUrl();allowed=False
        if url.scheme()=='qrc':allowed=url.path()=='/qtwebchannel/qwebchannel.js'
        elif url.isLocalFile():
            path=Path(url.toLocalFile()).resolve()
            allowed=path.is_relative_to(UI) or path.is_relative_to(ART)
        info.block(not allowed)


class LocalPage(QWebEnginePage):
    def acceptNavigationRequest(self,url,kind,main):
        return url.isLocalFile() and Path(url.toLocalFile()).resolve()==UI/'journey.html'

    def javaScriptConsoleMessage(self,level,message,line,source):
        # Keep errors available to the QA runner without printing data or scripts.
        if level==QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel:
            self.errors.append(str(message)[:250])


class JourneyBridge(QObject):
    changed=Signal();selected=Signal(int);activated=Signal(int)
    def __init__(self,payload,parent):
        super().__init__(parent);self.payload=payload
    @Property(str,notify=changed)
    def state(self):return json.dumps(self.payload,ensure_ascii=False)
    @Slot(int)
    def choose(self,index):
        if 0<=index<len(self.payload['items']):
            self.payload['current']=index;self.changed.emit();self.selected.emit(index)
    @Slot()
    def launch(self):self.activated.emit(self.payload['current'])


class WebJourneyBoard(QWidget):
    activated=Signal(int);selected=Signal(int)
    def __init__(self,items,progress=None,current=0,child=True,preview=False,reduced=False,parent=None):
        super().__init__(parent);self.child=child;self.current=current;self.ready=False;self.reduced=reduced
        progress=progress or {};names=NAMES_CHILD if child else NAMES_ADULT
        rows=[]
        from story_branches import BRANCHES
        for i,item in enumerate(items):
            total=3 if child else len(item[4]);done=max(0,min(total,progress.get(item[0],0)))
            rows.append({'id':item[0],'name':names[i],'title':item[1],'goal':item[2],
                         'total':total,'done':done,'words':list(item[3]) if child else [],'index':i,
                         'sample':'' if child else item[4][min(done,total-1)][1],
                         'branching':not child and item[0] in BRANCHES})
        from world_rewards import REWARDS
        rewards=[{'key':item[0],'asset':REWARDS[item[0]][0],'title':REWARDS[item[0]][1],
                  'unlocked':not preview and progress.get(item[0],0)>=3} for item in items if child and item[0] in REWARDS]
        payload={'child':child,'preview':preview,'reduced':bool(reduced),'suspended':False,'current':current,'items':rows,'rewards':rewards}
        self.bridge=JourneyBridge(payload,self);self.bridge.selected.connect(self.selection)
        self.bridge.activated.connect(self.activated)
        self.setMinimumHeight(440 if child else 450);self.setMinimumWidth(480)
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        layout=QVBoxLayout(self);layout.setContentsMargins(0,0,0,0);layout.setSpacing(0)
        self.view=QWebEngineView(self);self.view.setContextMenuPolicy(Qt.NoContextMenu)
        self.view.setAccessibleName('Сөздер әлемі' if child else 'Қаладағы сөйлесу оқиғалары')
        self.profile=QWebEngineProfile(self)
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.NoPersistentCookies)
        self.interceptor=LocalResources(self.profile);self.profile.setUrlRequestInterceptor(self.interceptor)
        self.profile.downloadRequested.connect(lambda download:download.cancel())
        self.page=LocalPage(self.profile,self.view);self.page.errors=[];self.page.setBackgroundColor(QColor('#FFF9F2'))
        settings=self.page.settings();settings.setAttribute(QWebEngineSettings.LocalContentCanAccessRemoteUrls,False)
        settings.setAttribute(QWebEngineSettings.JavascriptCanOpenWindows,False)
        settings.setAttribute(QWebEngineSettings.JavascriptCanAccessClipboard,False)
        self.channel=QWebChannel(self.page);self.channel.setPropertyUpdateInterval(0);self.channel.registerObject('journey',self.bridge);self.page.setWebChannel(self.channel)
        self.view.setPage(self.page);self.view.loadFinished.connect(self.loaded)
        self.notice=QLabel('Саяхат ашылып жатыр…');self.notice.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.view,1);layout.addWidget(self.notice)
        self.view.setUrl(QUrl.fromLocalFile(str(UI/'journey.html')))

    def selection(self,index):self.current=index;self.selected.emit(index)
    def loaded(self,ok):
        self.ready=bool(ok);self.notice.setVisible(not ok)
        if not ok:self.notice.setText('Көрініс ашылмады. Қосымшаны қайта ашыңыз.')
    def set_reduced(self,value):
        self.reduced=bool(value);self.bridge.payload['reduced']=self.reduced;self.bridge.changed.emit()
    def showEvent(self,event):
        self.bridge.payload['suspended']=False;self.bridge.changed.emit();super().showEvent(event)
    def hideEvent(self,event):
        self.bridge.payload['suspended']=True;self.bridge.changed.emit();super().hideEvent(event)
