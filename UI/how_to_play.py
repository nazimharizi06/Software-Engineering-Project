from pathlib import Path
import random
import pygame
from UI.theme import Theme, GOLD, IVORY, MUTED
from UI.cinematic import Cinematic

CHAPTERS = [
('Mission overview','Collect exam answers before your rivals.',[
('Your mission','Explore the campus, find professors and teaching assistants, and obtain exam answers through encounters.'),('Competition','Every player has their own hand and statistics. Compare answers collected, not just distance traveled.'),('Current match rules','The current build tracks answers but does not automatically declare a winner.')]),
('Multiplayer','Assemble your party.',[
('Host a match','Choose Multiplayer > Create Party. Share the six-character code with your friends.'),('Join a match','Choose Join Party, enter the code and wait in the lobby. Up to six players can join.'),('Start and connect','Only the host starts the match. Players can connect from different networks. A sleeping server may take a minute to wake.')]),
('Game interface','Read the board before acting.',[
('Turn indicator','The header shows your current location, turn number and active player. Move only when it is your turn.'),('Inspect and select','Click a tile to inspect it. Click your own character on your turn to select or deselect it.'),('Stats and hand','The stats panel tracks tiles moved, cards drawn and played, encounters, answers stolen and answers given. My Hand opens your inventory.')]),
('Movement and turns','Practice selecting and moving.',[
('Select your player','Click your character, then a highlighted adjacent tile. Click your character again to deselect.'),('Legal destinations','You can move horizontally, vertically or diagonally when the route is clear. Diagonal movement cannot cut through blocked corners.'),('Turn sequence','A legal move triggers contacts, NPC patrols and any resulting encounters. Draw a card if available, then pass the turn.')]),
('Campus navigation','Learn the six buildings.',[
('Campus map','Kunsela Hall, Donovan Hall, Student Center, Cayan Library, Campus Center and Wildcat Field House each have two floors.'),('Doors and exits','Green openings mark doors. Move through a legal entrance to enter a building; use its exit to return outside.'),('Stairs and windows','Amber stair tiles connect floors. Cyan windows allow sight but do not permit movement through walls.')]),
('Line of sight','Visibility is not the same as movement.',[
('Walls','Solid walls block sight and movement. Visibility highlights help you understand what your character can see.'),('Doors','Door openings allow movement and sight when the path is legal.'),('Windows','Windows can allow sight through a boundary but cannot be used as a passage. The exercise illustrates these boundary types.')]),
('Professors and TAs','Understand NPC contacts.',[
('Patrols','NPCs follow predefined routes and advance after player movement. An NPC may arrive on your tile even when it is not your turn.'),('Contact','An encounter can begin when a player and an NPC share a tile. Resolve the pending encounter before movement continues.'),('Restrictions','One attempt per personal turn, whether successful or not. You cannot collect answers from the same NPC twice.')]),
('Encounter actions','Practice the probability system.',[
('Persuasion','Base chance: 50%. A successful attempt awards exam answers; failure awards none.'),('Theft','Base chance: 40%. An eligible Success card adds 1, 2 or 3 percentage points.'),('Resolution','A random integer from 1 to 100 is rolled. A roll at or below the final chance succeeds. The practice rolls below do not affect your match.')]),
('Card system','Understand your inventory.',[
('Draw and inspect','A completed turn draws one card if available. Open My Hand to inspect your cards. Used cards enter the discard pile.'),('Success cards','During an encounter choose a Success card, then select theft. The bonus is applied and the card is consumed, even if the attempt fails.'),('Other cards','Movement, Location and Failure cards are defined in the deck but their effects are not active in the current match implementation.')]),
('Strategy and tips','Make every turn count.',[
('Plan your route','Look for legal paths to NPCs. Doors and stairs can provide shortcuts between areas.'),('Choose wisely','Persuasion currently has a higher success chance than theft even with a Success card. Consider your goals and available cards.'),('Play together','Watch the active player and resolve your encounter promptly. If disconnected, return to multiplayer and coordinate with your party.')])]

class HowToPlay:
    def __init__(self, display, gameStateManager):
        self.display = display
        self.gameStateManager = gameStateManager
        self.theme = Theme(display)
        self.cinematic = Cinematic(display)
        self.page = 0
        self.player = (2, 2)
        self.selected = False
        self.boundary = 0
        self.bonus = 0
        self.result = 'Choose an action to practice.'
        self.feedback = 'Click your player to begin.'
        self.tabs = [pygame.Rect(40, 150+i*43, 300, 38) for i in range(10)]
        self.back = pygame.Rect(40, 625, 300, 48)
        self.prev = pygame.Rect(365, 625, 200, 48)
        self.next = pygame.Rect(1040, 625, 200, 48)
        self.controls = []
        self.heading = pygame.font.SysFont('georgia,dejavuserif,serif', 34, bold=True)
        self.body = pygame.font.Font(None, 25)
        root = Path(__file__).resolve().parent.parent
        path = root / 'assets' / 'cinematic_campus.png'
        self.background = self.cinematic.background.copy()
        if path.exists():
            self.background = pygame.transform.smoothscale(pygame.image.load(str(path)).convert(), display.get_size())
        shade = pygame.Surface(display.get_size(), pygame.SRCALPHA)
        shade.fill((8,14,22,215))
        self.background.blit(shade,(0,0))
        self.art = {}
        for kind, filename in [('Movement','Mortenax.jpg'),('Location','Kafka.jpg'),('Success','Firefly.jpg'),('Failure','SilverWolf.jpg')]:
            path = root / 'CardsMain' / 'CardsMain' / 'Assets' / filename
            if path.exists():
                self.art[kind] = pygame.transform.smoothscale(pygame.image.load(str(path)).convert(),(56,65))

    def change(self, page):
        self.page = max(0,min(9,page))
        self.controls = []

    def handle_event(self,event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE: self.gameStateManager.set_state('main_menu')
            elif event.key in (pygame.K_RIGHT,pygame.K_DOWN): self.change(self.page+1)
            elif event.key in (pygame.K_LEFT,pygame.K_UP): self.change(self.page-1)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            p = event.pos
            if self.back.collidepoint(p): self.gameStateManager.set_state('main_menu')
            elif self.prev.collidepoint(p): self.change(self.page-1)
            elif self.next.collidepoint(p): self.change(self.page+1)
            else:
                for i,r in enumerate(self.tabs):
                    if r.collidepoint(p): self.change(i); return True
                for r,action in self.controls:
                    if r.collidepoint(p): action(); break
        return True

    def text(self,s,x,y,font=None,color=IVORY):
        self.theme.text(s,(x,y),font or self.body,color)

    def wrap(self,s,x,y,width,color=IVORY):
        line = ''
        for word in s.split():
            candidate = (line+' '+word).strip()
            if line and self.body.size(candidate)[0]>width:
                self.text(line,x,y,color=color); y+=23; line=word
            else: line=candidate
        if line: self.text(line,x,y,color=color); y+=23
        return y

    def control(self,rect,label,action,active=False):
        pygame.draw.rect(self.display,'#493c28' if active else '#263440',rect)
        pygame.draw.rect(self.display,GOLD if active or rect.collidepoint(pygame.mouse.get_pos()) else '#657078',rect,1)
        self.theme.centered(label,rect.center,self.theme.small,IVORY)
        self.controls.append((rect,action))

    def legal(self,col,row):
        x,y=self.player
        if not (0<=col<5 and 0<=row<5) or (col,row)==self.player or (col,row) in {(4,0),(4,1),(4,2)}: return False
        if max(abs(col-x),abs(row-y))!=1: return False
        return (col,y) not in {(4,0),(4,1),(4,2)} and (x,row) not in {(4,0),(4,1),(4,2)}

    def move(self,col,row):
        if (col,row)==self.player:
            self.selected=not self.selected; self.feedback='Choose a gold tile.' if self.selected else 'Player deselected.'
        elif self.selected and self.legal(col,row):
            self.player=(col,row); self.selected=False; self.feedback='Legal move! Select again.'
        else: self.feedback='Select your player or a legal tile.'

    def roll(self,theft):
        chance=40+self.bonus if theft else 50
        roll=random.randint(1,100)
        self.result=f'Roll {roll} / need {chance} or less: '+('SUCCESS' if roll<=chance else 'FAILED')
        if theft: self.bonus=0

    def practice(self):
        d=self.display; t=self.theme; x=935; y=260
        if self.page==3:
            self.text('MOVEMENT TRAINING',x,y-35,t.label,GOLD)
            for row in range(5):
                for col in range(5):
                    r=pygame.Rect(x+col*52,y+row*52,50,50)
                    pygame.draw.rect(d,'#59636c' if (col,row) in {(4,0),(4,1),(4,2)} else '#344c3e',r)
                    if self.selected and self.legal(col,row): pygame.draw.rect(d,GOLD,r.inflate(-6,-6),2)
                    if (col,row)==self.player:
                        pygame.draw.circle(d,'#4979ad',r.center,18); pygame.draw.circle(d,GOLD,r.center,18,2); t.centered('P1',r.center,t.label,IVORY)
                    self.controls.append((r,lambda c=col,a=row:self.move(c,a)))
            self.wrap(self.feedback,x,530,270,GOLD)
        elif self.page==5:
            self.text('BOUNDARY TRAINING',x,y-35,t.label,GOLD)
            for i,label in enumerate(['Wall','Door','Window']):
                self.control(pygame.Rect(x+i*90,y,84,38),label,lambda n=i:setattr(self,'boundary',n),self.boundary==i)
            pygame.draw.rect(d,'#344c3e',(x,y+60,260,120))
            pygame.draw.line(d,'#82909a',(x+130,y+60),(x+130,y+180),8)
            if self.boundary: pygame.draw.line(d,'#80c79b' if self.boundary==1 else '#68cce4',(x+130,y+100),(x+130,y+140),8)
            pygame.draw.circle(d,'#4979ad',(x+45,y+120),15)
            if self.boundary: pygame.draw.line(d,GOLD,(x+60,y+120),(x+220,y+120),2)
            self.wrap(['Sight blocked. Movement blocked.','Sight and movement through opening.','Sight through opening; movement blocked.'][self.boundary],x,y+195,260,GOLD)
        elif self.page in (7,8):
            self.text('PRACTICE ENCOUNTER',x,y-35,t.label,GOLD)
            if self.page==8:
                for i,kind in enumerate(['Movement','Location','Success','Failure']):
                    xx=x+(i%2)*130; yy=y+(i//2)*82
                    if kind in self.art: d.blit(self.art[kind],(xx,yy))
                    self.text(kind,xx,yy+65,t.label,GOLD if kind=='Success' else MUTED)
                yy=430
            else: yy=y
            self.text(f'Theft chance: {40+self.bonus}%',x,yy,t.small,GOLD)
            for i in range(4): self.control(pygame.Rect(x+i*66,yy+28,61,32),f'+{i}',lambda n=i:setattr(self,'bonus',n),self.bonus==i)
            self.control(pygame.Rect(x,yy+68,125,36),'Persuade',lambda:self.roll(False))
            self.control(pygame.Rect(x+135,yy+68,125,36),'Steal',lambda:self.roll(True))
            self.wrap(self.result,x,yy+109,270,GOLD)
        else:
            self.text('FIELD NOTES',x,y-35,t.label,GOLD)
            if self.page==4:
                for i,name in enumerate(['Kunsela Hall','Donovan Hall','Student Center','Cayan Library','Campus Center','Wildcat Field House']):
                    self.text(f'{i+1:02d}',x,y+i*43,t.small,GOLD); self.text(name,x+38,y+i*43,t.small)
            else:
                pygame.draw.circle(d,'#263440',(x+130,y+85),75); pygame.draw.circle(d,GOLD,(x+130,y+85),75,2)
                self.cinematic.icon('play' if self.page==1 else 'rules',x+130,y+85,GOLD)
                self.wrap({0:'Explore. Strategize. Collect answers.',1:'Share your code with your party.',2:'Watch the turn indicator and your hand.',6:'Contact on the same tile triggers encounters.',9:'Plan ahead and watch NPC patrols.'}[self.page],x,y+180,260,MUTED)

    def run(self):
        t=self.theme; c=self.cinematic; d=self.display
        self.controls=[]
        d.blit(self.background,(0,0)); c.draw_particles()
        self.text('CAMPUS CAPERS / FIELD MANUAL',40,18,t.label,GOLD)
        self.text('HOW TO PLAY',40,48,self.heading,GOLD)
        c.ornament(40,115,1200)
        for i,r in enumerate(self.tabs):
            pygame.draw.rect(d,'#493c28' if i==self.page else '#19232e',r)
            pygame.draw.rect(d,GOLD if i==self.page or r.collidepoint(pygame.mouse.get_pos()) else '#414d55',r,1)
            self.text(f'{i+1:02d}  {CHAPTERS[i][0]}',r.x+12,r.y+9,t.small,GOLD if i==self.page else IVORY)
        t.panel(pygame.Rect(360,150,880,460))
        title,subtitle,sections=CHAPTERS[self.page]
        self.text(f'CHAPTER {self.page+1:02d}',385,170,t.label,GOLD)
        self.text(title.upper(),385,195,self.heading)
        self.text(subtitle,385,240,t.small,MUTED)
        pygame.draw.line(d,'#89734d',(385,270),(900,270))
        y=285
        for heading,description in sections:
            self.text(heading,385,y,t.body,GOLD)
            y=self.wrap(description,385,y+32,515)+15
        pygame.draw.line(d,'#414d55',(915,220),(915,590))
        self.practice()
        t.button(self.back,'BACK TO MENU'); t.button(self.prev,'PREVIOUS',enabled=self.page>0); t.button(self.next,'NEXT',primary=True,enabled=self.page<9)
        t.centered(f'{self.page+1:02d} / 10',(800,649),t.body,GOLD)
        self.text('ARROW KEYS / NAVIGATE     ESC / BACK',40,690,t.label,MUTED)
