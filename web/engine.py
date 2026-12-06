"""Shared simulation for the VioletOS game and the browser preview."""
import math

# Alternating axis-aligned legs. Each landing has a height and a square deck.
# Widths describe the bridges between decks, in tiles.
COURSES = [
    ("Practice", "First Steps", "Learn the roll on wide terraces and gentle ramps.", 45,
     [(0,0,4), (8,0,3), (8,7,1.5), (13,7,0)], [3,3,3]),
    ("Beginner", "Switchback", "Cut through the switchback and slip past the sweeper.", 45,
     [(0,0,4), (6,0,3), (6,7,2), (12,7,1), (12,12,0)], [3,2,3,2]),
    ("Intermediate", "Narrow Gauge", "Line up early. These narrow bridges leave little room to drift.", 40,
     [(0,0,5), (8,0,3.8), (8,6,2.2), (16,6,1), (16,12,0)], [2,1,2,1]),
    ("Aerial", "Skyway", "Cross the high catwalks and time your turn around two sweepers.", 40,
     [(0,0,7), (0,7,5.5), (7,7,4.5), (7,15,2), (14,15,0)], [2,1,2,2]),
    ("Silly", "Reverse Grade", "Roll uphill against gravity, then brake on the descent.", 45,
     [(0,0,0), (7,0,2), (7,7,4), (13,7,5), (13,14,1)], [3,2,2,1]),
    ("Ultimate", "Final Descent", "Thread the thin rails and dodge the guards on the last descent.", 45,
     [(0,0,7), (6,0,6), (6,7,5), (13,7,3), (13,13,2), (20,13,0)], [2,1,2,1,1]),
]


class Course:
    def __init__(self, index):
        self.index = index
        self.rank, self.title, self.description, self.limit, self.points, widths = COURSES[index]
        self.tiles = set()
        for x, y, z in self.points:
            for i in range(-2, 2):
                for j in range(-2, 2):
                    self.tiles.add((x+i, y+j))
        for k, width in enumerate(widths):
            x,y,_ = self.points[k]
            u,v,_ = self.points[k+1]
            for a in range(x, max(x+1,u)):
                for b in range(y, max(y+1,v)):
                    for side in range(-(width//2), width-width//2):
                        self.tiles.add((a + (side if y!=v else 0), b + (side if x!=u else 0)))
        self.prizes = [(p[0]+0.25, p[1]+0.25) for p in self.points[1:-1]]
        self.guards = list(range(1, len(self.points)-1, 2)) if index else []
        vertices = [self.iso(i+dx, j+dy) for i,j in self.tiles for dx,dy in [(0,0),(1,0),(1,1),(0,1)]]
        left,right = min(p[0] for p in vertices), max(p[0] for p in vertices)
        top,bottom = min(p[1] for p in vertices), max(p[1] for p in vertices)
        self.scale = min(620/(right-left), 380/(bottom-top+1.4))
        self.ox = 360 - (left+right)*self.scale/2
        self.oy = 242 - (top+bottom+1.1)*self.scale/2

    def height(self,x,y):
        # A two-tile landing at either end of each sloping bridge.
        for a,b in zip(self.points,self.points[1:]):
            dx,dy=b[0]-a[0],b[1]-a[1]
            along = x-a[0] if dx else y-a[1]
            across = y-a[1] if dx else x-a[0]
            if abs(across)<=2.001 and -2.001<=along<=dx+dy+2.001:
                t=min(1,max(0,(along-2)/(dx+dy-4)))
                return a[2]+(b[2]-a[2])*t
        return 0

    def iso(self,x,y):
        return ((x-y)*1.38, (x+y)*0.48-self.height(x,y)*0.85)

    def project(self,x,y):
        u,v=self.iso(x,y)
        return (self.ox+u*self.scale, self.oy+v*self.scale)

    def guard(self,k,t):
        x,y,_=self.points[k]
        return (x+math.sin(t*1.8+k)*1.34,y+0.6)


class Race:
    def __init__(self,index):
        self.course=Course(index)
        self.x,self.y,_=self.course.points[0]
        self.vx=self.vy=self.time=self.recover=0.0
        self.checkpoint=self.falls=self.gems=0
        self.collected=set()
        self.state="ready"

    def step(self,seconds,horizontal,vertical):
        if self.state!="racing":
            return
        # Short substeps keep narrow spans and checkpoints solid at low display rates.
        seconds=max(0,seconds)
        self.time+=seconds
        if self.time>=self.course.limit:
            self.state="timeout"
            return
        dt=min(seconds,0.12)
        steps=int(dt*100)+1
        for _ in range(steps):
            self.advance(dt/steps,horizontal,vertical)
            if self.state!="racing":
                return

    def advance(self,dt,horizontal,vertical):
        if self.recover>0:
            self.recover-=dt
            return
        # Undo the flat isometric projection so a drag along a bridge follows it.
        power=min(1,(horizontal*horizontal+vertical*vertical)**0.5)
        ax=horizontal/1.38+vertical/0.48
        ay=vertical/0.48-horizontal/1.38
        factor=power/max(0.00001,(ax*ax+ay*ay)**0.5)
        ax*=factor
        ay*=factor
        c=self.course
        h=c.height(self.x,self.y)
        slope_x=(c.height(self.x+0.01,self.y)-h)*100
        slope_y=(c.height(self.x,self.y+0.01)-h)*100
        drag=2.9 if abs(ax)+abs(ay)>0.02 else 6.0
        self.vx+=(ax*13-slope_x*2.2-self.vx*drag)*dt
        self.vy+=(ay*13-slope_y*2.2-self.vy*drag)*dt
        self.x+=self.vx*dt
        self.y+=self.vy*dt
        hit=(math.floor(self.x),math.floor(self.y)) not in c.tiles
        for k in c.guards:
            gx,gy=c.guard(k,self.time)
            hit=hit or (gx-self.x)**2+(gy-self.y)**2<0.24
        if hit:
            self.falls+=1
            self.time+=2
            self.x,self.y,_=c.points[self.checkpoint]
            self.vx=self.vy=0
            self.recover=0.65
            if self.time>=c.limit:
                self.state="timeout"
            return
        for k,(gx,gy) in enumerate(c.prizes):
            if k not in self.collected and (gx-self.x)**2+(gy-self.y)**2<0.7:
                self.collected.add(k)
                self.gems+=1
        for k in range(self.checkpoint+1,len(c.points)):
            x,y,_=c.points[k]
            if (x-self.x)**2+(y-self.y)**2<1.5:
                self.checkpoint=k
                if k==len(c.points)-1:
                    self.state="won"

    def sprites(self):
        c=self.course
        items=[]
        for k,(x,y) in enumerate(c.prizes):
            if k not in self.collected:
                items.append(("gem",)+c.project(x,y))
        for k in c.guards:
            items.append(("guard",)+c.project(*c.guard(k,self.time)))
        if self.recover<=0 or int(self.recover*10)%2==0:
            items.append(("ball",)+c.project(self.x,self.y))
        return sorted(items,key=lambda a:a[2])
