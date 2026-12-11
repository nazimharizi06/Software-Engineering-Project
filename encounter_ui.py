"""Campus Capers: map-ready dramatic NPC confrontation overlay.

Game owns map/movement/turns. Instantiate EncounterUI(on_cards=..., on_result=...).
Call ui.open(npc, player_name, player_location) only after a map collision / interaction.
Call ui.begin_turn(player_name) once per actual player turn, ui.handle_event(event)
while open, and ui.draw(screen) after drawing the map.

Card callback: on_cards(ui) -> int bonus (or None to leave unchanged).
Result callback: on_result(result, npc, player_name) for inventory / rewards.
No card is fabricated or consumed by this module.
"""
import math
import pygame
from encounter import EncounterAction, EncounterSession, EncounterTracker, context_for_npc

INK=(13,18,30); DEEP=(24,32,51); GOLD=(255,202,94); PAPER=(249,235,201)
MUTED=(170,185,196); RED=(243,103,105); MINT=(104,225,174); PURPLE=(130,99,183)
THEMES = {
    'npc-library': ((73,112,103),(126,74,62),(222,172,128),(106,166,121),'books'),
    'npc-kunsela': ((72,109,117),(53,52,59),(214,166,124),(220,221,205),'board'),
    'npc-donovan': ((90,104,141),(161,103,58),(226,178,133),(81,128,184),'lockers'),
    'npc-campus': ((116,100,129),(49,48,62),(186,129,96),(127,89,152),'office'),
    'npc-student': ((95,101,151),(111,64,126),(221,160,122),(200,110,94),'lounge'),
}

def _r(s,c,x,y,w,h): pygame.draw.rect(s,c,(int(x),int(y),int(w),int(h)))

def _portrait(npc, tick, resolved):
    """Original exaggerated, looming pixel character and comic confrontation set."""
    key = npc.npc_id if npc.npc_id in THEMES else ('npc-donovan' if (npc.role.lower().strip() == 'ta' or 'teaching assistant' in npc.role.lower()) else 'npc-kunsela')
    bg,hair,skin,shirt,kind = THEMES[key]
    is_ta = npc.role.lower().strip() == 'ta' or 'teaching assistant' in npc.role.lower()
    hair = (91,48,43) if is_ta else (53,52,59)
    shirt = (143,94,169) if is_ta else (220,221,205)
    low=pygame.Surface((320,165)); low.fill(bg)
    _r(low,tuple(max(0,v-22) for v in bg),0,115,320,50)
    for x in range(0,320,20):
        pygame.draw.line(low,tuple(min(255,v+22) for v in bg),(160,80),(x,0),1)
    if kind=='books':
        for x in (8,250):
            _r(low,(72,51,53),x,8,62,105)
            for yy in (15,47,79):
                for j in range(8): _r(low,[(236,177,96),(113,175,157),(185,111,134)][j%3],x+5+j*7,yy,5,25)
    elif kind=='board':
        _r(low,(60,54,47),8,11,112,84);_r(low,(35,78,67),13,16,102,74)
        for i in range(4):_r(low,(189,220,183),20,30+i*13,78-i*11,2)
    elif kind=='lockers':
        for x in (10,254):
            for i in range(3):
                _r(low,(72,84,113),x+i*18,13,17,100);_r(low,(151,172,193),x+i*18+4,26,8,2)
    elif kind=='office':
        _r(low,(54,79,85),10,13,105,86);_r(low,(157,197,205),16,19,93,74)
        _r(low,(90,59,54),233,112,87,30)
    else:
        for x in (10,247):_r(low,(98,68,113),x,95,64,40);_r(low,(164,129,172),x,88,64,15)
        _r(low,(56,69,92),15,15,52,75)
    bob=round(math.sin(tick*.003)*2)
    cx=164; y=15+bob
    # Looming shoulders and oversized face. Portrait intentionally fills scene.
    _r(low,(17,23,35),cx-86,y+95,172,70)
    _r(low,shirt,cx-79,y+99,158,66)
    if is_ta:
        _r(low,hair,cx-70,y+24,25,125)
        _r(low,hair,cx+45,y+24,25,125)
    _r(low,skin,cx-24,y+86,48,27)
    _r(low,(28,31,44),cx-66,y+12,132,93)
    _r(low,skin,cx-59,y+25,118,78)
    _r(low,hair,cx-64,y+7,128,33)
    _r(low,hair,cx-64,y+29,14,52);_r(low,hair,cx+50,y+29,14,52)
    # Menacing eyebrows and stare, with comic glint.
    _r(low,(37,34,42),cx-45,y+50,37,9);_r(low,(37,34,42),cx+9,y+50,37,9)
    _r(low,(246,243,220),cx-44,y+61,38,19);_r(low,(246,243,220),cx+7,y+61,38,19)
    _r(low,(23,31,42),cx-26,y+62,14,18);_r(low,(23,31,42),cx+20,y+62,14,18)
    _r(low,(255,255,255),cx-22,y+63,4,5);_r(low,(255,255,255),cx+24,y+63,4,5)
    _r(low,(129,75,70),cx-15,y+91,30,5)
    if resolved:
        _r(low,(251,223,191),cx-18,y+90,36,5)
    if is_ta:
        _r(low,hair,cx-62,y+8,124,19)
        _r(low,hair,cx-60,y+24,40,13)
        _r(low,hair,cx-62,y+37,12,76)
        _r(low,hair,cx+50,y+24,12,89)
        _r(low,(231,145,133),cx-44,y+82,13,5)
        _r(low,(231,145,133),cx+31,y+82,13,5)
        _r(low,(151,69,79),cx-12,y+92,24,4)
        _r(low,(240,202,116),cx-61,y+88,6,9)
        _r(low,(240,202,116),cx+55,y+88,6,9)
        _r(low,(235,235,245),cx+29,y+116,24,17)
        _r(low,(85,63,122),cx+33,y+120,16,4)
    else:
        for x in (cx-48,cx+7):
            pygame.draw.rect(low,(42,48,54),(x,y+59,42,25),3)
        _r(low,(42,48,54),cx-7,y+66,14,3)
        _r(low,(150,55,62),cx-7,y+114,14,40)
        _r(low,(150,55,62),cx-11,y+110,22,9)
    # Panic sweat / suspicion symbols.
    _r(low,(112,220,247),cx+74,y+54,6,19)
    _r(low,(112,220,247),cx+76,y+76,7,7)
    return pygame.transform.scale(low,(768,396))

class EncounterUI:
    """Pygame overlay; no direct dependencies on teammates' map or card classes."""
    def __init__(self, tracker=None, on_cards=None, on_result=None):
        self.tracker=tracker if tracker is not None else EncounterTracker()
        self.on_cards=on_cards
        self.on_result=on_result
        self.npc=None; self.player_name=None; self.session=None
        self.action=EncounterAction.PERSUASION
        self.card_bonus=0; self.message=''; self.details=''; self._result=None
        self._buttons={}; self._fonts=None; self._notice=None
        self.remote_submit=None; self.waiting=False

    @property
    def is_open(self): return self.npc is not None
    @property
    def last_result(self): return self._result
    @property
    def notice(self): return self._notice

    def begin_turn(self, player_name):
        """Call exactly once at the start of that player's actual game turn."""
        self.tracker.begin_turn(player_name)

    def open(self,npc,player_name,player_location,card_bonus=0):
        """Map calls on valid proximity; returns False on location/cooldown refusal."""
        if self.is_open:return False
        session=EncounterSession(tracker=self.tracker)
        refusal=session.start(context_for_npc(player_name,player_location,npc))
        if refusal is not None:
            self._notice=refusal.value
            return False
        self.npc=npc;self.player_name=player_name;self.session=session
        self.card_bonus=int(card_bonus);self.action=EncounterAction.PERSUASION
        self._result=None;self._notice=None
        self.message='YOU HAVE BEEN SPOTTED.'
        self.details='That look says: "Where is your homework?"'
        return True

    def open_remote(self, npc, player_name, submit):
        self.close()
        self.npc=npc; self.player_name=player_name; self.remote_submit=submit
        self.action=EncounterAction.PERSUASION; self.card_bonus=0; self._result=None
        self.message="YOU HAVE BEEN SPOTTED."
        self.details="Choose persuasion or theft, then press Enter."

    def show_remote_result(self, data):
        from types import SimpleNamespace
        self.waiting=False
        self.action=EncounterAction(data["action"])
        self.card_bonus=data["bonus"]
        self._result=SimpleNamespace(success=data["success"])
        self.message="EXAM ANSWERS SECURED!" if data["success"] else "THE STARE WAS TOO POWERFUL!"
        self.details=f'Roll {data["roll"]}/100 | Chance {data["chance"]}% | ESC to return'

    def close(self):
        self.remote_submit=None; self.waiting=False; self._result=None
        self.npc=None;self.player_name=None;self.session=None;self._buttons={}

    def choose(self,action):
        if self.is_open and self._result is None and not self.waiting:self.action=action

    def cards(self):
        """Delegates card selection to team code; no synthetic card inventory."""
        if not self.is_open or self._result is not None or self.waiting:return
        if self.on_cards is None:
            self.message='CARD DECK NOT CONNECTED'
            self.details='Cards are available in a connected match.'
            return
        try:
            value=self.on_cards(self)
            if value is not None:
                self.card_bonus=int(value)
                self.message='CARD BONUS APPLIED!'
                self.details=f'Card bonus: {self.card_bonus:+d}%'
        except (ValueError,TypeError) as exc:
            self.message='CARD SELECTION FAILED';self.details=str(exc)

    def set_card_bonus(self,bonus):
        """Alternative to returning a bonus from the card callback."""
        self.card_bonus=int(bonus)

    def attempt(self):
        if not self.is_open or self._result is not None or self.waiting:return None
        if self.remote_submit is not None:
            self.waiting=True
            self.details='Waiting for server result...'
            self.remote_submit(self.action.value)
            return None
        try:
            result=self.session.attempt(self.action,card_bonus=self.card_bonus)
            self._result=result
            self.message='EXAM ANSWERS SECURED!' if result.success else 'THE STARE WAS TOO POWERFUL!'
            self.details=f'Roll {result.roll}/100   |   Chance {result.final_chance}%   |   {result.action.value.upper()}'
            if self.on_result is not None:self.on_result(result,self.npc,self.player_name)
            return result
        except (ValueError,RuntimeError) as exc:
            self.message='ENCOUNTER UNAVAILABLE';self.details=str(exc)
            return None

    def handle_event(self,event):
        if not self.is_open:return False
        if event.type==pygame.KEYDOWN:
            if event.key==pygame.K_ESCAPE:
                if self.remote_submit is None or self._result is not None:self.close()
            elif event.key in (pygame.K_1,pygame.K_KP1):self.choose(EncounterAction.PERSUASION)
            elif event.key in (pygame.K_2,pygame.K_KP2):self.choose(EncounterAction.THEFT)
            elif event.key in (pygame.K_c,pygame.K_3):self.cards()
            elif event.key in (pygame.K_RETURN,pygame.K_KP_ENTER,pygame.K_SPACE):self.attempt()
            return True
        if event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
            for key,rect in self._buttons.items():
                if rect.collidepoint(event.pos):
                    if key=='persuade':self.choose(EncounterAction.PERSUASION)
                    elif key=='steal':self.choose(EncounterAction.THEFT)
                    elif key=='cards':self.cards()
                    elif key=='attempt':self.attempt()
                    elif key=='close':
                        if self.remote_submit is None or self._result is not None:self.close()
                    break
            return True
        return event.type in (pygame.MOUSEBUTTONUP,pygame.KEYUP)

    def draw(self,screen):
        if not self.is_open:return
        screen.fill((19,57,48))
        w,h=screen.get_size(); scale=min(w/960,h/640)
        ox=(w-960*scale)/2; oy=(h-640*scale)/2
        s=pygame.Surface((960,640)); s.fill((19,57,48))
        tick=pygame.time.get_ticks()
        # Original animated felt pattern, inspired by retro card tables.
        for i in range(18):
            points=[]
            for x in range(-40,1001,12):
                y=i*43-50+18*math.sin(x*.009+i*.48+tick*.00045)
                points.append((x,int(y)))
            pygame.draw.lines(s,(25,72,59),False,points,9)
        if self._fonts is None:
            self._fonts=tuple(pygame.font.SysFont('arial,helvetica,dejavusans',n,True) for n in (34,23,17,13))
        big,mid,small,tiny=self._fonts
        def text(msg,x,y,font=small,color=(245,248,255),center=False):
            img=font.render(str(msg),True,(255,255,255))
            s.blit(img,(x-img.get_width()//2 if center else x,y))
        def panel(r,color,edge=(12,30,29)):
            pygame.draw.rect(s,(10,27,25),r.move(0,6),border_radius=10)
            pygame.draw.rect(s,edge,r,border_radius=10)
            pygame.draw.rect(s,color,r.inflate(-6,-6),border_radius=8)
        self._buttons={}
        def button(key,r,title,color,enabled=True):
            panel(r,color if enabled else (65,76,73))
            if title.startswith('[') and ']' in title:
                shortcut, label = title.split(']',1)
                text(label.strip(),r.centerx,r.y+7,small,(245,248,255),True)
                text(shortcut+']',r.centerx,r.bottom-19,tiny,(245,248,255),True)
            else:
                text(title,r.centerx,r.y+13,small,(245,248,255),True)
            if enabled:self._buttons[key]=r
        panel(pygame.Rect(20,18,920,62),(34,42,47))
        text('CAMPUS CAPERS / ENCOUNTER',40,33,mid,(117,232,218))
        text('ONE ATTEMPT',820,38,tiny,(245,248,255),True)
        panel(pygame.Rect(20,96,225,505),(35,43,49))
        text('SUCCESS PROBABILITY',132,116,small,(117,232,218),True)
        chance=max(0,min(100,(50 if self.action==EncounterAction.PERSUASION else 40)+(self.card_bonus if self.action==EncounterAction.THEFT or self.remote_submit is None else 0)))
        panel(pygame.Rect(38,153,189,90),(38,104,164))
        text(f'{chance}%',132,165,big,(245,248,255),True)
        text('SUCCESS CHANCE',132,211,tiny,(245,248,255),True)
        panel(pygame.Rect(38,258,189,70),(163,62,65))
        text(f'{self.card_bonus:+d}%',132,269,mid,(245,248,255),True)
        text('CARD BONUS',132,301,tiny,(245,248,255),True)
        text('PLAYER',132,353,tiny,(188,215,230),True)
        text(str(self.player_name)[:16],132,373,small,(245,248,255),True)
        text('REWARD',132,421,tiny,(188,215,230),True)
        text('EXAM ANSWER',132,442,small,(117,232,218),True)
        locked=self._result is not None or self.waiting
        button('cards',pygame.Rect(38,526,189,49),'[C] CARDS',(112,77,155),not locked)
        panel(pygame.Rect(262,96,678,250),(35,43,49))
        portrait=pygame.transform.scale(_portrait(self.npc,tick,self._result is not None),(440,227))
        s.blit(portrait,(274,107))
        text(self.npc.name.rstrip("0123456789").rstrip()[:18],821,145,mid,(117,232,218),True)
        text(("Kunsela" if self.npc.location.lower().startswith("kunsela") else self.npc.location)[:19],821,190,tiny,(188,215,230),True)
        text('FACE YOUR',821,250,tiny,(245,248,255),True)
        text('EXAM FATE',821,269,tiny,(245,248,255),True)
        for key,action,x,title,odds,color,symbol in [('persuade',EncounterAction.PERSUASION,292,'PERSUADE','50% BASE',(45,107,165),'P'),('steal',EncounterAction.THEFT,505,'STEAL','40% BASE',(170,64,70),'S')]:
            selected=self.action==action
            r=pygame.Rect(x,360 if selected else 371,190,143)
            panel(r,(241,226,189),GOLD if selected else (14,35,32))
            pygame.draw.rect(s,color,r.inflate(-18,-18),border_radius=6)
            text(title,r.centerx,r.y+43,mid,(245,248,255),True)
            text('[1]' if key=='persuade' else '[2]',r.centerx,r.y+88,tiny,(245,248,255),True)
            if not locked:self._buttons[key]=r
        button('attempt',pygame.Rect(723,385,199,55),'[ENTER] PLAY',(190,108,39),not locked)
        button('close',pygame.Rect(723,451,199,49),'[ESC] RETURN',(57,99,88),self.remote_submit is None or self._result is not None)
        panel(pygame.Rect(262,529,678,72),(35,43,49))
        text(self.message[:62],280,540,small,MINT if self._result and self._result.success else (117,232,218))
        text(self.details[:82],280,566,tiny,(245,248,255))
        text('CHOOSE AN ACTION CARD  /  PLAY TO RESOLVE',480,616,tiny,(245,248,255),True)
        screen.blit(pygame.transform.scale(s,(round(960*scale),round(640*scale))),(round(ox),round(oy)))
        self._buttons={key:pygame.Rect(round(ox+r.x*scale),round(oy+r.y*scale),round(r.w*scale),round(r.h*scale)) for key,r in self._buttons.items()}
