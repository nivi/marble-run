# VioletOS portrait client. This section is appended to the simulation and artwork.
import time
import base64
import zlib
import violet

BG, PANEL, INK, MUTED, PURPLE, PEACH = [
    violet.rgb(*bytes.fromhex(c)) for c in ("111217","1a1b22","f3f0fa","b0acbb","bea5ff","ffb279")
]

class Phone:
    def __init__(self):
        self.s=violet.Screen()
        self.best=violet.load("best",{})
        if not isinstance(self.best,dict):
            self.best={}
        self.sound=violet.load("sound",True)
        self.visible=True
        self.anchor=None
        self.dx=self.dy=0
        self.page="play"
        self.icons={}
        for kind,encoded in SPRITES.items():
            # Convert the tiny masked sprites to opaque row spans just once.
            raw=zlib.decompress(base64.b64decode(encoded))
            rows=[]
            for row in range(52):
                a=row*208
                opaque=[x for x in range(52) if raw[a+4*x+3]>=128]
                if opaque:
                    lo,hi=min(opaque),max(opaque)+1
                    rows.append((lo,row,raw[a+lo*4:a+hi*4]))
            self.icons[kind]=rows
        self.select(0)

    def select(self,index):
        self.race=Race(index)
        self.previous=[]
        self.plate=zlib.decompress(base64.b64decode(PLATES[index]))
        self.anchor=None
        self.dx=self.dy=0
        self.page="play"
        self.draw()

    def text(self,x,y,value,size=32,color=INK,bold=False,bg=BG):
        self.s.text(x,y,value,size,color,bold,bg)

    def action(self,y,title,primary=False):
        self.s.button(32,y,656,118,title,PURPLE if primary else PANEL,BG if primary else INK,40)

    def draw(self):
        s=self.s;r=self.race;c=r.course
        s.fill(BG)
        s.header("Marble Circuit")
        self.text(40,258,"COURSE  %02d / 06"%(c.index+1),24,PURPLE,True)
        if self.page=="courses":
            self.text(40,310,"Course select",64,INK,True)
            for i,row in enumerate(COURSES):
                self.action(470+146*i,"%02d    %s"%(i+1,row[1]),i==c.index)
            self.action(1380,"Back")
        else:
            self.text(36,304,c.title,64,INK,True)
            self.frame(False)
            if r.state in ("ready","paused","won","timeout"):
                label={"ready":"Drag in the direction you want to roll.","paused":"Run paused.","won":"Finish reached!  %.2f seconds"%r.time,"timeout":"Time ran out."}[r.state]
                self.text(34,993,label,32)
                best=self.best.get(str(c.index))
                self.text(34,1058,"BEST   "+(("%.2f s"%best) if best else "—"),24,MUTED)
                title={"ready":"Start run","paused":"Resume run","won":"Next course" if c.index<5 else "Race again","timeout":"Try again"}[r.state]
                self.action(1150,title,True)
                self.action(1290,"Course select")
                self.action(1430,"Sound on" if self.sound else "Sound off")
            else:
                self.text(34,1000,"Roll to the flag. Avoid red guards.",32)
                self.s.rect(32,1100,656,264,PANEL,26)
                self.s.circle(360,1232,72,0xff302d3c)
                self.s.circle(360,1232,36,PURPLE)
                self.action(1430,"Pause run")
        s.show()

    def frame(self,present=True):
        s=self.s;r=self.race
        s.rect(0,412,720,72,PANEL)
        self.text(30,426,"TIME  %04.1f"%max(0,r.course.limit-r.time),32,INK,True,PANEL)
        self.text(410,426,"GEMS  %d / %d"%(r.gems,len(r.course.prizes)),32,PEACH,True,PANEL)
        top=484
        if not present:
            s.fb[top*2880:(top+488)*2880]=self.plate
        else:
            # Restore only the old sprite rectangles from the cached scenery.
            for left,upper in self.previous:
                for row in range(upper,upper+52):
                    a=(row*720+left)*4
                    dest=top*2880+a
                    s.fb[dest:dest+208]=self.plate[a:a+208]
        self.previous=[]
        for kind,x,y in r.sprites():
            # The bottom of the sprite touches its position on the course.
            x=int(x)-26; y=int(y)+top-43
            self.previous.append((x,y-top))
            for dx,dy,data in self.icons[kind]:
                offset=((y+dy)*720+x+dx)*4
                s.fb[offset:offset+len(data)]=data
        if present:
            s.show(412,560)
        if self.anchor:
            length=max(1,(self.dx**2+self.dy**2)**0.5)
            s.rect(276,1148,168,168,PANEL)
            s.circle(360,1232,72,0xff302d3c)
            s.circle(360+40*self.dx/length,1232+40*self.dy/length,32,PURPLE)
            s.show(1148,168)

    def beep(self,freq):
        if self.sound:
            violet.beep(freq,48)

    def touch(self,e):
        r=self.race
        if not e: return
        if e.kind=="blur":
            self.visible=False
            self.anchor=None
            self.dx=self.dy=0
            if r.state=="racing":r.state="paused"
            return
        if e.focus:
            self.visible=True
            self.draw()
            return
        if not self.visible:return
        if self.page=="courses":
            if e.down and 32<=e.x<688:
                slot=(e.y-470)//146
                if 0<=slot<6 and (e.y-470)%146<118:self.select(slot)
                elif 1380<=e.y<1498:self.page="play";self.draw()
            return
        if r.state!="racing":
            if not e.down or not 32<=e.x<688:return
            if 1150<=e.y<1268:
                if r.state=="won" and r.course.index<5:self.select(r.course.index+1)
                elif r.state in ("timeout","won"):self.select(r.course.index)
                self.race.state="racing"
                self.beep(660);self.draw()
            elif 1290<=e.y<1408:self.page="courses";self.draw()
            elif 1430<=e.y<1548:
                self.sound=not self.sound
                violet.save("sound",self.sound)
                self.draw()
            return
        if e.down and 1430<=e.y<1548 and 32<=e.x<688:
            r.state="paused";self.anchor=None;self.dx=self.dy=0;self.draw()
        elif e.down:
            self.anchor=(e.x,e.y)
        elif e.move and self.anchor:
            self.dx=(e.x-self.anchor[0])/90
            self.dy=(e.y-self.anchor[1])/90
        elif e.up:
            self.anchor=None;self.dx=self.dy=0
            self.s.rect(276,1148,168,168,PANEL)
            self.s.circle(360,1232,72,0xff302d3c)
            self.s.circle(360,1232,36,PURPLE)
            self.s.show(1148,168)

    def run(self):
        last=time.monotonic()
        for event in violet.events(timeout=0.035):
            now=time.monotonic()
            r=self.race
            if self.visible and r.state=="racing" and now-last>=0.032:
                gems,falls=r.gems,r.falls
                r.step(now-last,self.dx,self.dy)
                if r.state=="won":
                    key=str(r.course.index)
                    self.best[key]=min(self.best.get(key,r.time),r.time)
                    violet.save("best",self.best)
                    self.beep(1100)
                elif r.falls>falls:self.beep(156)
                elif r.gems>gems:self.beep(880)
                if r.state!="racing":self.draw()
                else:self.frame()
                last=now
            elif r.state!="racing" or not self.visible:
                last=now
            self.touch(event)

if __name__=="__main__":
    Phone().run()
