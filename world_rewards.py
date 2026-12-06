from pathlib import Path

REWARDS={
    'kids-home':('house','Жайлы үй','Қоянның үйі дайын!'),
    'kids-forest':('friends','Орман достары','Қоян мен кірпі достасты!'),
    'kids-fruit':('garden','Алма бағы','Бағыңда алма пісті!'),
    'kids-sky':('balloon','Әуе шары','Аспанға әуе шары көтерілді!'),
    'kids-school':('book','Сиқырлы кітап','Әлеміңде жаңа кітап ашылды!'),
    'kids-picnic':('picnic','Достардың демалысы','Достарың саяхатқа жиналды!'),
}

def unlocked(progress):
    return [key for key in REWARDS if progress.get(key,0)>=3]

def reward_picture(key,parent=None,size=170):
    from PySide6.QtSvgWidgets import QSvgWidget
    name,title,_=REWARDS[key]
    image=QSvgWidget(str(Path(__file__).with_name('assets')/'scenes'/'rewards'/(name+'.svg')),parent)
    image.setFixedSize(size,size);image.setAccessibleName(title)
    return image
