import pygame
import json
import random
import sys
import os
import time
import traceback

# --- Configurações de Cores e Constantes ---
BLACK = (0, 0, 0)
WHITE = (240, 240, 240)
GRAY = (40, 40, 40)
DARK_GRAY = (25, 25, 25)
LIGHT_GRAY = (100, 100, 100)
GREEN = (0, 200, 0)
PALE_GREEN = (144, 238, 144)
YELLOW = (255, 255, 0)
RED = (220, 20, 60)
PALE_RED = (240, 128, 128)
BLUE = (65, 105, 225)
GOLD = (255, 215, 0)
CYAN = (0, 255, 255)
POSITIONS = ['GOL', 'FIXO', 'ALA', 'PIVO']
COLOR_PALETTE = [
    (255, 0, 0), (0, 128, 0), (0, 0, 255), (255, 255, 0),
    (255, 165, 0), (128, 0, 128), (255, 192, 203), (135, 206, 235),
    (255, 255, 255), (128, 128, 128), (0, 0, 0), (165, 42, 42),
    (0, 0, 139), (255, 215, 0), (75, 0, 130), (245, 245, 220),
    (128, 0, 0), (0, 128, 128), (128, 128, 0), (0, 0, 128),
    (192, 192, 192), (0, 255, 0), (255, 0, 255), (173, 216, 230)
]

# --- Classes Auxiliares ---
class Player:
    def __init__(self, name, position, attack, defense, stamina, technique, experience):
        self.name, self.position = name, position
        self.attack, self.defense, self.stamina, self.technique, self.experience = attack, defense, stamina, technique, experience
        self.temp_modifiers, self.games_injured, self.stats = {}, 0, {'Gols': 0}
    def get_attribute(self, attr):
        return max(0, min(99, getattr(self, attr, 50) + self.temp_modifiers.get(attr, 0)))
    def get_overall(self):
        weights = {'attack': 1.2, 'technique': 1.2, 'defense': 1.0, 'experience': 1.0, 'stamina': 0.8}
        return int(sum(self.get_attribute(attr) * w for attr, w in weights.items()) / sum(weights.values()))
    def to_dict(self):
        return {'name': self.name, 'position': self.position, 'attack': self.attack, 'defense': self.defense, 'stamina': self.stamina, 'technique': self.technique, 'experience': self.experience}
    @classmethod
    def from_dict(cls, data):
        return cls(data.get('name','Novo Jogador'), data.get('position','ALA'), data.get('attack',50), data.get('defense',50), data.get('stamina',50), data.get('technique',50), data.get('experience',50))

class Team:
    def __init__(self, name, country_code, color=None, players=None):
        self.name, self.country_code = name, country_code
        self.color = color or (random.randint(50, 200), random.randint(50, 200), random.randint(50, 200))
        self.players = [Player.from_dict(p) for p in players] if players else []
        self.lineup, self.bench, self.stats, self.group = [], [], {}, None
        self.reset_stats()
    def get_effective_power(self, tactic, p_type):
        if not self.lineup: return 0
        attack = sum(p.get_attribute('attack') + p.get_attribute('technique') for p in self.lineup) / (len(self.lineup) * 2) if self.lineup else 0
        defense = sum(p.get_attribute('defense') + p.get_attribute('stamina') for p in self.lineup) / (len(self.lineup) * 2) if self.lineup else 0
        if tactic == 'Ofensiva': attack *= 1.2; defense *= 0.85
        elif tactic == 'Defensiva': attack *= 0.85; defense *= 1.2
        return attack if p_type == 'attack' else defense
    def end_of_round_update(self):
        for player in self.players: player.temp_modifiers = {}; player.games_injured = max(0, player.games_injured - 1)
    def reset_stats(self):
        self.stats = {'P': 0, 'J': 0, 'V': 0, 'E': 0, 'D': 0, 'GP': 0, 'GC': 0, 'SG': 0}
        for p in self.players: p.stats = {'Gols': 0}
    def to_dict(self):
        return {'name': self.name, 'country_code': self.country_code, 'color': self.color, 'players': [p.to_dict() for p in self.players]}
    @classmethod
    def from_dict(cls, data):
        return cls(data.get('name'), data.get('country_code'), data.get('color'), data.get('players', []))

class Group:
    def __init__(self, name, teams):
        self.name, self.teams = name, teams
        for team in self.teams: team.group = name
        self.matches, self.standings = [], []
    def get_round_matches(self, round_num):
        if round_num == 0: return [(self.teams[0], self.teams[1]), (self.teams[2], self.teams[3])]
        if round_num == 1: return [(self.teams[0], self.teams[2]), (self.teams[1], self.teams[3])]
        return [(self.teams[0], self.teams[3]), (self.teams[1], self.teams[2])]
    def simulate_match(self, team1, team2, tactic1, tactic2, top_scorers):
        p1_atk, p2_atk = team1.get_effective_power(tactic1, 'attack'), team2.get_effective_power(tactic2, 'attack')
        p1_def, p2_def = team1.get_effective_power(tactic1, 'defense'), team2.get_effective_power(tactic2, 'defense')
        g1 = max(0, int(random.gauss(p1_atk / 20 - p2_def / 40, 1.5)))
        g2 = max(0, int(random.gauss(p2_atk / 20 - p1_def / 40, 1.5)))
        team1.stats['J'] += 1; team2.stats['J'] += 1; team1.stats['GP'] += g1; team2.stats['GP'] += g2
        team1.stats['GC'] += g2; team2.stats['GC'] += g1; team1.stats['SG'] = team1.stats['GP']-team1.stats['GC']; team2.stats['SG'] = team2.stats['GP']-team2.stats['GC']
        if g1 > g2: team1.stats['V'] += 1; team1.stats['P'] += 3; team2.stats['D'] += 1
        elif g2 > g1: team2.stats['V'] += 1; team2.stats['P'] += 3; team1.stats['D'] += 1
        else: team1.stats['E'] += 1; team2.stats['E'] += 1; team1.stats['P'] += 1; team2.stats['P'] += 1
        for _ in range(g1):
            if team1.lineup: p = random.choice(team1.lineup); p.stats['Gols'] += 1; top_scorers[p.name] = top_scorers.get(p.name, 0) + 1
        for _ in range(g2):
            if team2.lineup: p = random.choice(team2.lineup); p.stats['Gols'] += 1; top_scorers[p.name] = top_scorers.get(p.name, 0) + 1
        self.matches.append((team1, team2, f"{g1}-{g2}"))
    def update_standings(self):
        self.standings = sorted(self.teams, key=lambda t: (t.stats['P'], t.stats['SG'], t.stats['GP']), reverse=True)

class KnockoutStage:
    def __init__(self, name, teams):
        self.name, self.teams = name, teams
        self.matches_tuples, self.results, self.is_complete = [], {}, False
    def simulate(self, top_scorers):
        winners = []
        self.matches_tuples = []
        for i in range(0, len(self.teams), 2):
            t1, t2 = self.teams[i], self.teams[i+1]
            self.matches_tuples.append((t1, t2))
            g1 = max(0, int(random.gauss(t1.get_effective_power('Normal', 'attack')/20 - t2.get_effective_power('Normal', 'defense')/40, 1.5)))
            g2 = max(0, int(random.gauss(t2.get_effective_power('Normal', 'attack')/20 - t1.get_effective_power('Normal', 'defense')/40, 1.5)))
            if g1 == g2: g1 += 1 if random.random() > 0.5 else 0; g2 += 1 if g1 == g2 else 0
            for _ in range(g1):
                if t1.lineup: p = random.choice(t1.lineup); p.stats['Gols'] += 1; top_scorers[p.name] = top_scorers.get(p.name, 0) + 1
            for _ in range(g2):
                if t2.lineup: p = random.choice(t2.lineup); p.stats['Gols'] += 1; top_scorers[p.name] = top_scorers.get(p.name, 0) + 1
            winners.append(t1 if g1 > g2 else t2)
            self.results[t1.name], self.results[t2.name] = (t2.name, f"{g1}-{g2}"), (t1.name, f"{g2}-{g1}")
        self.teams, self.is_complete = winners, True
        return winners

class EventManager:
    def __init__(self):
        self.events = [{'type': 'boost', 'attr': 'attack', 'value': 10, 'message': "está inspirado! +10 de Ataque."}, {'type': 'boost', 'attr': 'defense', 'value': 10, 'message': "está focado! +10 de Defesa."}, {'type': 'injury', 'duration': 1, 'message': "sofreu uma pequena lesão e ficará de fora por 1 jogo."}]
    def trigger_event(self, team):
        eligible = [p for p in team.players if p.games_injured == 0]
        if not eligible: return None
        p, e = random.choice(eligible), random.choice(self.events)
        if e['type'] == 'boost': p.temp_modifiers[e['attr']] = e['value']
        elif e['type'] == 'injury': p.games_injured = e['duration']
        return f"NOTÍCIAS: {p.name} ({team.country_code}) {e['message']}"

class TextInput:
    def __init__(self, initial_string="", rect=None, font=None, max_len=25):
        self.rect, self.font, self.text, self.active, self.max_len = rect, font, initial_string, False, max_len
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN: self.active = self.rect.collidepoint(event.pos) if self.rect else False
        if self.active and event.type == pygame.KEYDOWN:
            if event.key == pygame.K_BACKSPACE: self.text = self.text[:-1]
            elif event.key == pygame.K_RETURN: self.active = False
            elif len(self.text) < self.max_len and (event.unicode.isalnum() or event.unicode.isspace()): self.text += event.unicode
    def draw(self, screen):
        if not self.rect or not self.font: return
        color = WHITE if self.active else LIGHT_GRAY
        pygame.draw.rect(screen, DARK_GRAY, self.rect)
        pygame.draw.rect(screen, color, self.rect, 2)
        screen.blit(self.font.render(self.text, True, color), (self.rect.x + 5, self.rect.y + 5))

class MatchSim:
    def __init__(self, team1, team2, tactic1, tactic2):
        self.t1, self.t2 = team1, team2
        self.tac1, self.tac2 = tactic1, tactic2
        self.score1, self.score2 = 0, 0
        self.last_event_check = -1
        self.goal_scorers_t1 = []
        self.goal_scorers_t2 = []

    def update(self, current_time):
        goal_event = None
        if int(current_time) > self.last_event_check:
            self.last_event_check = int(current_time)
            p1_atk = self.t1.get_effective_power(self.tac1, 'attack')
            p2_def = self.t2.get_effective_power(self.tac2, 'defense')
            p2_atk = self.t2.get_effective_power(self.tac2, 'attack')
            p1_def = self.t1.get_effective_power(self.tac1, 'defense')

            chance1 = 0.04 + (p1_atk - p2_def) / 600
            if random.random() < chance1 and self.t1.lineup:
                self.score1 += 1
                scorer = random.choice(self.t1.lineup)
                self.goal_scorers_t1.append(scorer)
                goal_event = (self.t1, scorer)

            chance2 = 0.04 + (p2_atk - p1_def) / 600
            if random.random() < chance2 and self.t2.lineup:
                self.score2 += 1
                scorer = random.choice(self.t2.lineup)
                self.goal_scorers_t2.append(scorer)
                goal_event = (self.t2, scorer)
        return goal_event

    def run_full_simulation(self):
        p1_atk = self.t1.get_effective_power(self.tac1, 'attack')
        p2_def = self.t2.get_effective_power(self.tac2, 'defense')
        self.score1 = max(0, int(random.gauss(p1_atk / 20 - p2_def / 40, 1.5)))
        p2_atk = self.t2.get_effective_power(self.tac2, 'attack')
        p1_def = self.t1.get_effective_power(self.tac1, 'defense')
        self.score2 = max(0, int(random.gauss(p2_atk / 20 - p1_def / 40, 1.5)))

        self.goal_scorers_t1 = [random.choice(self.t1.lineup) for _ in range(self.score1)] if self.t1.lineup else []
        self.goal_scorers_t2 = [random.choice(self.t2.lineup) for _ in range(self.score2)] if self.t2.lineup else []


    def get_score_str(self):
        return f"{self.score1} - {self.score2}"

# --- Classe Principal do Jogo ---
class WorldCup:
    def __init__(self, screen, clock, fonts, background_surface):
        self.screen, self.clock, self.fonts, self.background_surface = screen, clock, fonts, background_surface
        self.running, self.game_state = True, "main_menu"
        self.all_teams = self.load_teams_data()
        self.player1_teams, self.player2_teams = [], []
        self.player1_tactic, self.player2_tactic = "Normal", "Normal"
        self.groups, self.knockout_stages = [], {}
        self.current_round, self.game_mode, self.active_player_selection = 0, 1, 1
        self.top_scorers, self.last_events, self.winner, self.round_results = {}, [], None, []
        self.event_manager = EventManager()
        self.result_reveal_timer, self.revealed_results_count = 0, 0
        self.message, self.message_timer = "", 0
        self.team_to_edit, self.editor_inputs = None, []
        self.scroll_y = 0
        self.editor_scroll_y = 0
        self.player_team_to_manage = None
        self.lineup_queue = []
        self.live_scores = {}
        self.simulation_time = 0
        self.simulation_speed = 1
        self.last_update_time = 0
        self.simulation_running = False
        self.active_simulations = []
        self.goal_feed = []
        self.return_to_state = ""
        # Atributos da tela de partida

    def load_teams_data(self):
        try:
            with open("teams.json", 'r', encoding='utf-8') as f: return [Team.from_dict(data) for data in json.load(f)]
        except (FileNotFoundError, json.JSONDecodeError):
            self.show_message("Erro: 'teams.json' não encontrado ou inválido.", 5)
            return [Team.from_dict({"name": f"Time {i}", "country_code": chr(65+i), "players": [{"name": f"Jogador {j}", "position": "ALA", "attack": 70, "defense": 70, "stamina": 70, "technique": 70, "experience": 70} for j in range(8)]}) for i in range(4)]

    def new_game(self):
        self.player1_teams, self.player2_teams = [], []
        self.player1_tactic, self.player2_tactic = "Normal", "Normal"
        self.groups, self.current_round, self.knockout_stages = [], 0, {}
        self.top_scorers, self.last_events, self.winner = {}, [], None
        self.active_player_selection = 1; self.game_state = "team_selection"
        self.scroll_y = 0

    def show_message(self, text, duration=2):
        self.message, self.message_timer = text, time.time() + duration

    def advance_to_knockout_stage(self):
        qualified = [team for group in self.groups for team in group.standings[:2]]
        if len(qualified) < 2: self.show_message("Times insuficientes para o mata-mata."); self.game_state = "main_menu"; return
        random.shuffle(qualified)
        num = len(qualified)
        stage_name = "Final" if num == 2 else "Quartas de Final" if num == 8 else "Oitavas de Final" if num == 16 else f"Fase de {num}"
        self.knockout_stages = {stage_name: KnockoutStage(stage_name, qualified)}
        self.game_state = "knockout_hub"

    def handle_end_of_round(self):
        self.round_results = []
        for group in self.groups:
            matches = group.get_round_matches(self.current_round)
            for t1, t2 in matches:
                tac1 = self.player1_tactic if t1 in self.player1_teams else 'Normal'
                tac2 = self.player2_tactic if t2 in self.player2_teams else 'Normal'
                group.simulate_match(t1, t2, tac1, tac2, self.top_scorers)
                self.round_results.append(group.matches[-1])
            group.update_standings()
        self.current_round += 1
        self.revealed_results_count = 0
        self.result_reveal_timer = time.time()
        self.game_state = "round_results"

    def save_team_edits(self):
        if not self.team_to_edit: return
        try:
            with open("teams.json", 'r+', encoding='utf-8') as f:
                all_data = json.load(f)
                for i, team_data in enumerate(all_data):
                    if team_data.get('country_code') == self.team_to_edit.country_code:
                        self.team_to_edit.name = self.editor_inputs[0].text
                        # Rebuild players list from editor inputs
                        new_players = []
                        for p_idx in range(len(self.team_to_edit.players)):
                            base_idx = 1 + p_idx * 6
                            player_data = {
                                'name': self.editor_inputs[base_idx].text,
                                'position': self.team_to_edit.players[p_idx].position,
                                'attack': int(self.editor_inputs[base_idx + 1].text),
                                'defense': int(self.editor_inputs[base_idx + 2].text),
                                'stamina': int(self.editor_inputs[base_idx + 3].text),
                                'technique': int(self.editor_inputs[base_idx + 4].text),
                                'experience': int(self.editor_inputs[base_idx + 5].text)
                            }
                            new_players.append(Player.from_dict(player_data))
                        self.team_to_edit.players = new_players
                        all_data[i] = self.team_to_edit.to_dict()
                        break
                f.seek(0); f.truncate()
                json.dump(all_data, f, indent=4, ensure_ascii=False)
            self.show_message("Time salvo com sucesso!")
        except Exception as e: self.show_message(f"Erro ao salvar: {e}", 4)

    def run(self):
        handlers = {"main_menu": self.handle_main_menu_events, "team_selection": self.handle_team_selection_events, "team_editor_selection": self.handle_team_editor_selection_events, "team_editor": self.handle_team_editor_events, "group_stage_hub": self.handle_group_stage_hub_events, "standings": self.handle_standings_events, "round_results": self.handle_round_results_events, "knockout_hub": self.handle_knockout_hub_events, "winner_screen": self.handle_winner_screen_events, "lineup_screen": self.handle_lineup_screen_events, "live_round_screen": self.handle_live_round_events, "top_scorers_screen": self.handle_top_scorers_screen_events}
        drawers = {"main_menu": self.draw_main_menu, "team_selection": self.draw_team_selection, "team_editor_selection": self.draw_team_editor_selection, "team_editor": self.draw_team_editor, "group_stage_hub": self.draw_group_stage_hub, "standings": self.draw_standings, "round_results": self.draw_round_results, "knockout_hub": self.draw_knockout_hub, "winner_screen": self.draw_winner_screen, "lineup_screen": self.draw_lineup_screen, "live_round_screen": self.draw_live_round_screen, "top_scorers_screen": self.draw_top_scorers_screen}
        while self.running:
            self.screen.blit(self.background_surface, (0, 0))
            if self.game_state in handlers: handlers[self.game_state]()
            if self.game_state in drawers: drawers[self.game_state]()
            if self.message and time.time() < self.message_timer: draw_text(self.screen, self.message, self.fonts['medium'], WHITE, self.screen.get_width()/2, 30)
            pygame.display.flip(); self.clock.tick(60)

    def start_lineup_phase(self):
        self.lineup_queue = []
        self.upcoming_matches = []

        player1_team = self.player1_teams[0] if self.player1_teams else None
        player2_team = self.player2_teams[0] if self.game_mode == 2 and self.player2_teams else None
        human_teams = [t for t in [player1_team, player2_team] if t]

        # Group Stage
        if self.current_round < 3:
            for group in self.groups:
                matches_this_round = group.get_round_matches(self.current_round)
                self.upcoming_matches.extend(matches_this_round)
                for t1, t2 in matches_this_round:
                    if t1 in human_teams: self.lineup_queue.append(t1)
                    if t2 in human_teams: self.lineup_queue.append(t2)

        # Knockout Stage
        elif self.knockout_stages:
            stage = list(self.knockout_stages.values())[0]
            if not stage.is_complete:
                # Build match tuples if not already done
                if not stage.matches_tuples:
                     for i in range(0, len(stage.teams), 2):
                        stage.matches_tuples.append((stage.teams[i], stage.teams[i+1]))

                for t1, t2 in stage.matches_tuples:
                    self.upcoming_matches.append((t1,t2))
                    if t1 in human_teams: self.lineup_queue.append(t1)
                    if t2 in human_teams: self.lineup_queue.append(t2)

        # Remove duplicates from lineup queue
        self.lineup_queue = list(dict.fromkeys(self.lineup_queue))
        self.process_next_in_lineup_queue()

    def process_next_in_lineup_queue(self):
        if self.lineup_queue:
            self.player_team_to_manage = self.lineup_queue.pop(0)
            self.game_state = 'lineup_screen'
        else:
            # All human players have set their lineups, start the simulation
            self.start_live_round()
            self.game_state = 'live_round_screen'

    def start_live_round(self):
        self.live_scores = {}
        self.active_simulations = []
        for t1, t2 in self.upcoming_matches:
            self.live_scores[(t1.name, t2.name)] = "0 - 0"
            tac1 = self.player1_tactic if t1 in self.player1_teams else 'Normal'
            tac2 = self.player2_tactic if t2 in self.player2_teams else 'Normal'
            sim = MatchSim(t1, t2, tac1, tac2)
            self.active_simulations.append(sim)

        self.simulation_time = 0
        self.simulation_speed = 1
        self.last_update_time = time.time()
        self.simulation_running = True
        self.goal_feed = []

    def handle_main_menu_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT: self.running = False
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = event.pos
                if pygame.Rect(self.screen.get_width()/2-175, 300, 350, 60).collidepoint(pos): self.game_mode = 1; self.new_game()
                elif pygame.Rect(self.screen.get_width()/2-175, 380, 350, 60).collidepoint(pos): self.game_mode = 2; self.new_game()
                elif pygame.Rect(self.screen.get_width()/2-175, 460, 350, 60).collidepoint(pos):
                    self.editor_scroll_y = 0
                    self.game_state = "team_editor_selection"
                elif pygame.Rect(self.screen.get_width()/2-175, 540, 350, 60).collidepoint(pos): self.running = False

    def setup_editor_inputs(self):
        self.editor_inputs = []
        if not self.team_to_edit: return
        self.editor_inputs.append(TextInput(self.team_to_edit.name, pygame.Rect(self.screen.get_width()/2 - 150, 60, 300, 30), self.fonts['medium']))
        for p_idx, p in enumerate(self.team_to_edit.players):
            y = 150 + p_idx * 40
            self.editor_inputs.append(TextInput(p.name, pygame.Rect(50, y, 200, 35), self.fonts['small']))
            for a_idx, attr in enumerate(['attack', 'defense', 'stamina', 'technique', 'experience']):
                self.editor_inputs.append(TextInput(str(p.get_attribute(attr)), pygame.Rect(350 + a_idx * 80, y, 60, 35), self.fonts['small']))

    def handle_team_selection_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return

            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    list_area_y_start = 120
                    list_area_y_end = self.screen.get_height() - 80
                    if list_area_y_start < event.pos[1] < list_area_y_end:
                        for i, team in enumerate(self.all_teams):
                            y_pos = 150 + i * 40 - self.scroll_y
                            button_rect = pygame.Rect(50, y_pos, self.screen.get_width() - 100, 35)
                            if button_rect.collidepoint(event.pos):
                                if self.active_player_selection == 1 and team not in self.player2_teams:
                                    self.player1_teams = [team]
                                    if self.game_mode == 1:
                                        self.start_group_stage()
                                    else:
                                        self.active_player_selection = 2
                                        self.scroll_y = 0 # Reset scroll for player 2
                                elif self.active_player_selection == 2 and team not in self.player1_teams:
                                    self.player2_teams = [team]
                                    self.start_group_stage()
                                break
                elif event.button == 4:  # Scroll up
                    self.scroll_y -= 40
                elif event.button == 5:  # Scroll down
                    self.scroll_y += 40

                # Clamp scroll_y to bounds
                max_scroll_y = max(0, len(self.all_teams) * 40 - (self.screen.get_height() - 250))
                self.scroll_y = max(0, min(self.scroll_y, max_scroll_y))

    def handle_team_editor_selection_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT: self.running = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                if pygame.Rect(self.screen.get_width()/2 - 100, self.screen.get_height() - 80, 200, 50).collidepoint(event.pos): self.game_state = "main_menu"; return
                for i, team in enumerate(self.all_teams):
                    if pygame.Rect(50, 100 + i * 25, self.screen.get_width() - 100, 23).collidepoint(event.pos):
                        self.team_to_edit = team; self.setup_editor_inputs(); self.game_state = "team_editor"; break

    def handle_team_editor_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return

            # Pass event to all text inputs first
            for inp in self.editor_inputs:
                inp.handle_event(event)

            # Then, handle button clicks specifically
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mouse_pos = event.pos

                # --- Palette Click ---
                palette_start_x = self.screen.get_width() / 2 + 280
                palette_start_y = 50
                for i, color in enumerate(COLOR_PALETTE):
                    row = i // 8
                    col = i % 8
                    rect = pygame.Rect(palette_start_x + col * 30, palette_start_y + row * 30, 25, 25)
                    if rect.collidepoint(mouse_pos):
                        self.team_to_edit.color = color
                        return

                # --- Per-player Button Clicks ---
                # Iterate over a copy of the list to safely modify the original
                for i, player in enumerate(list(self.team_to_edit.players)):
                    y_pos = 150 + i * 40
                    x_start_attrs = 350

                    # Position button
                    pos_rect = pygame.Rect(x_start_attrs - 75, y_pos, 60, 35)
                    if pos_rect.collidepoint(mouse_pos):
                        # Find the actual player in the original list to modify
                        p_to_mod = self.team_to_edit.players[i]
                        current_pos_index = POSITIONS.index(p_to_mod.position)
                        p_to_mod.position = POSITIONS[(current_pos_index + 1) % len(POSITIONS)]
                        return # Action taken, exit to re-render

                    # Remove button
                    remove_rect = pygame.Rect(x_start_attrs + 5 * 80 + 50, y_pos, 35, 35)
                    if remove_rect.collidepoint(mouse_pos):
                        self.team_to_edit.players.pop(i)
                        self.setup_editor_inputs() # Rebuild UI
                        return # UI changed, exit

                # --- General Button Clicks ---
                # These are checked only if no per-player button was clicked

                # Add Player Button
                if len(self.team_to_edit.players) < 12: # Add a limit
                    add_player_y = 150 + len(self.team_to_edit.players) * 40
                    if pygame.Rect(50, add_player_y, 200, 35).collidepoint(mouse_pos):
                        self.team_to_edit.players.append(Player.from_dict({}))
                        self.setup_editor_inputs() # Rebuild UI
                        return # UI changed, exit

                # Save and Exit Button
                save_rect = pygame.Rect(0,0,250,50)
                save_rect.center = (self.screen.get_width()/2 - 150, self.screen.get_height() - 60)
                if save_rect.collidepoint(mouse_pos):
                    self.save_team_edits()
                    self.game_state = "team_editor_selection"
                    return

                # Exit without Saving Button
                exit_rect = pygame.Rect(0,0,250,50)
                exit_rect.center = (self.screen.get_width()/2 + 150, self.screen.get_height() - 60)
                if exit_rect.collidepoint(mouse_pos):
                    # Just go back, don't save. The in-memory changes will be discarded.
                    self.game_state = "team_editor_selection"
                    return

    def start_group_stage(self):
        for team in self.all_teams: team.lineup = team.players[:5]; team.bench = team.players[5:8]; team.reset_stats()
        teams = self.all_teams[:]; random.shuffle(teams)
        self.groups = [Group(f"Grupo {chr(65 + i)}", teams[i*4:(i+1)*4]) for i in range(len(teams)//4)]
        self.game_state = "group_stage_hub"

    def handle_group_stage_hub_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT: self.running = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                pos = event.pos
                if pygame.Rect(50, 100, 280, 50).collidepoint(pos): self.game_state = "standings"
                elif pygame.Rect(50, 160, 280, 50).collidepoint(pos):
                    self.return_to_state = "group_stage_hub"
                    self.game_state = "top_scorers_screen"
                elif pygame.Rect(self.screen.get_width() - 350, 100, 300, 60).collidepoint(pos):
                    if self.current_round < 3:
                        self.start_lineup_phase()
                    else:
                        self.advance_to_knockout_stage()

    def handle_round_results_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT: self.running = False
            if event.type == pygame.MOUSEBUTTONDOWN: self.game_state = "group_stage_hub"
        if time.time() - self.result_reveal_timer > 0.5:
            self.result_reveal_timer = time.time()
            if self.revealed_results_count < len(self.round_results): self.revealed_results_count += 1

    def handle_standings_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT: self.running = False
            if event.type == pygame.MOUSEBUTTONDOWN: self.game_state = "group_stage_hub"

    def handle_knockout_hub_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT: self.running = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                pos = event.pos
                if pygame.Rect(0,0,250,50, center=(self.screen.get_width()/2, self.screen.get_height() - 170)).collidepoint(pos):
                    self.return_to_state = "knockout_hub"
                    self.game_state = "top_scorers_screen"
                    return

                stage = list(self.knockout_stages.values())[0]
                if not stage.is_complete:
                    self.start_lineup_phase()
                else:
                    if stage.name != "Final":
                        winners = stage.teams; self.knockout_stages.pop(stage.name)
                        num = len(winners); next_name = "Final" if num == 2 else "Quartas de Final" if num == 8 else f"Fase de {num}"
                        self.knockout_stages[next_name] = KnockoutStage(next_name, winners)
                    else: self.winner = stage.teams[0]; self.knockout_stages.pop("Final"); self.game_state = "winner_screen"

    def handle_winner_screen_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT: self.running = False
            if event.type == pygame.MOUSEBUTTONDOWN: self.winner = None; self.game_state = "main_menu"

    def run_instant_simulation(self):
        for sim in self.active_simulations:
            sim.run_full_simulation()
            self.live_scores[(sim.t1.name, sim.t2.name)] = sim.get_score_str()

    def finalize_round_results(self):
        self.round_results = []
        is_knockout = self.current_round >= 3

        if not is_knockout:
            for sim in self.active_simulations:
                t1, t2, g1, g2 = sim.t1, sim.t2, sim.score1, sim.score2
                t1.stats['J'] += 1; t2.stats['J'] += 1; t1.stats['GP'] += g1; t2.stats['GP'] += g2
                t1.stats['GC'] += g2; t2.stats['GC'] += g1; t1.stats['SG'] = t1.stats['GP']-t1.stats['GC']; t2.stats['SG'] = t2.stats['GP']-t2.stats['GC']
                if g1 > g2: t1.stats['V'] += 1; t1.stats['P'] += 3; t2.stats['D'] += 1
                elif g2 > g1: t2.stats['V'] += 1; t2.stats['P'] += 3; t1.stats['D'] += 1
                else: t1.stats['E'] += 1; t2.stats['E'] += 1; t1.stats['P'] += 1; t2.stats['P'] += 1

                for player in sim.goal_scorers_t1:
                    player.stats['Gols'] += 1; self.top_scorers[player.name] = self.top_scorers.get(player.name, 0) + 1
                for player in sim.goal_scorers_t2:
                    player.stats['Gols'] += 1; self.top_scorers[player.name] = self.top_scorers.get(player.name, 0) + 1

                self.round_results.append((t1, t2, f"{g1}-{g2}"))
            for group in self.groups: group.update_standings()
            self.current_round += 1
        else: # Knockout logic
            stage = list(self.knockout_stages.values())[0]
            winners = []
            for sim in self.active_simulations:
                t1, t2, g1, g2 = sim.t1, sim.t2, sim.score1, sim.score2
                if g1 == g2: g1 += 1 if random.random() > 0.5 else 0; g2 += 1 if g1 == g2 else 0

                # Note: The number of goals might change here due to tie-breaking.
                # The live simulation scorers are a record of what was shown, but the final stats must match the final score.
                # We will add the recorded scorers, and then add filler goals if the score was adjusted.
                for player in sim.goal_scorers_t1:
                    player.stats['Gols'] += 1; self.top_scorers[player.name] = self.top_scorers.get(player.name, 0) + 1
                for player in sim.goal_scorers_t2:
                    player.stats['Gols'] += 1; self.top_scorers[player.name] = self.top_scorers.get(player.name, 0) + 1

                # Add tie-breaker goals
                if g1 > sim.score1 and t1.lineup:
                    p = random.choice(t1.lineup); p.stats['Gols'] += 1; self.top_scorers[p.name] = self.top_scorers.get(p.name, 0) + 1
                if g2 > sim.score2 and t2.lineup:
                    p = random.choice(t2.lineup); p.stats['Gols'] += 1; self.top_scorers[p.name] = self.top_scorers.get(p.name, 0) + 1

                winners.append(t1 if g1 > g2 else t2)
                stage.results[t1.name], stage.results[t2.name] = (t2.name, f"{g1}-{g2}"), (t1.name, f"{g2}-{g1}")
            stage.teams, stage.is_complete = winners, True


    def handle_live_round_events(self):
        # --- Clock & Simulation Update ---
        if self.simulation_running:
            current_time = time.time()
            delta_time_seconds = current_time - self.last_update_time
            self.simulation_time += delta_time_seconds * self.simulation_speed
            self.last_update_time = current_time

            for sim in self.active_simulations:
                goal_event = sim.update(self.simulation_time)
                if goal_event:
                    self.live_scores[(sim.t1.name, sim.t2.name)] = sim.get_score_str()
                    team, scorer = goal_event
                    message = f"GOL! {scorer.name} ({team.country_code})"
                    self.goal_feed.insert(0, message)
                    if len(self.goal_feed) > 6:
                        self.goal_feed.pop()


            if self.simulation_time >= 40:
                self.simulation_time = 40
                self.simulation_running = False
                self.finalize_round_results()

        # --- Input Event Handling ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT: self.running = False
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = event.pos
                speed_1x_rect = pygame.Rect(0,0,60,40); speed_1x_rect.center = (self.screen.get_width()/2 - 70, self.screen.get_height() - 150)
                if speed_1x_rect.collidepoint(pos): self.simulation_speed = 1
                speed_2x_rect = pygame.Rect(0,0,60,40); speed_2x_rect.center = (self.screen.get_width()/2, self.screen.get_height() - 150)
                if speed_2x_rect.collidepoint(pos): self.simulation_speed = 2
                speed_4x_rect = pygame.Rect(0,0,60,40); speed_4x_rect.center = (self.screen.get_width()/2 + 70, self.screen.get_height() - 150)
                if speed_4x_rect.collidepoint(pos): self.simulation_speed = 4

                action_rect = pygame.Rect(0,0,300,50); action_rect.center = (self.screen.get_width()/2, self.screen.get_height() - 80)
                if action_rect.collidepoint(pos):
                    if self.simulation_running: # Skip button
                        self.simulation_running = False
                        self.run_instant_simulation()
                        self.finalize_round_results()
                    else: # Continue button
                        # The robust way to decide where to go is to check if knockout has been set up.
                        hub_state = "knockout_hub" if self.knockout_stages else "group_stage_hub"
                        self.game_state = hub_state

    def handle_top_scorers_screen_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.return_to_state:
                    self.game_state = self.return_to_state

    def draw_main_menu(self):
        draw_text(self.screen, "Copa do Mundo de Futsal", self.fonts['large'], WHITE, self.screen.get_width()/2, 100)
        draw_modern_button(self.screen, "1 Jogador", pygame.Rect(0,0,350,60), self.fonts['medium'], center_pos=(self.screen.get_width()/2, 300))
        draw_modern_button(self.screen, "2 Jogadores", pygame.Rect(0,0,350,60), self.fonts['medium'], center_pos=(self.screen.get_width()/2, 380))
        draw_modern_button(self.screen, "Editor de Times", pygame.Rect(0,0,350,60), self.fonts['medium'], center_pos=(self.screen.get_width()/2, 460))
        draw_modern_button(self.screen, "Sair", pygame.Rect(0,0,350,60), self.fonts['medium'], center_pos=(self.screen.get_width()/2, 540))

    def draw_team_selection(self):
        title = f"Jogador {self.active_player_selection}, Escolha seu Time" if self.game_mode == 2 else "Escolha seu Time"
        draw_text(self.screen, title, self.fonts['large'], WHITE, self.screen.get_width()/2, 50)

        list_area_y_start = 120
        list_area_y_end = self.screen.get_height() - 80

        for i, team in enumerate(self.all_teams):
            y_pos = 150 + i * 40 - self.scroll_y

            if y_pos > list_area_y_start - 40 and y_pos < list_area_y_end:
                 text_color = get_contrasting_text_color(team.color)
                 draw_modern_button(self.screen, team.name, pygame.Rect(50, y_pos, self.screen.get_width() - 100, 35), self.fonts['small'], color=team.color, text_color=text_color)

    def draw_team_editor_selection(self):
        draw_text(self.screen, "Selecione um Time para Editar", self.fonts['large'], WHITE, self.screen.get_width() / 2, 50)
        for i, team in enumerate(self.all_teams):
            text_color = get_contrasting_text_color(team.color)
            draw_modern_button(self.screen, team.name, pygame.Rect(50, 100 + i * 25, self.screen.get_width() - 100, 23), self.fonts['small'], color=team.color, text_color=text_color)
        draw_modern_button(self.screen, "Voltar", pygame.Rect(0,0,200,50), self.fonts['medium'], center_pos=(self.screen.get_width()/2, self.screen.get_height() - 60))

    def draw_team_editor(self):
        if not self.team_to_edit: self.game_state = "team_editor_selection"; return
        self.screen.blit(self.background_surface, (0, 0))
        draw_text(self.screen, "Editor de Times", self.fonts['large'], WHITE, self.screen.get_width() / 2, 20)
        if self.editor_inputs: self.editor_inputs[0].draw(self.screen)

        # --- Color Palette ---
        draw_text(self.screen, "Cor do Time:", self.fonts['medium'], WHITE, self.screen.get_width() / 2 + 200, 75, align="midright")
        pygame.draw.rect(self.screen, self.team_to_edit.color, (self.screen.get_width() / 2 + 210, 60, 50, 30))
        pygame.draw.rect(self.screen, WHITE, (self.screen.get_width() / 2 + 210, 60, 50, 30), 1)


        palette_start_x = self.screen.get_width() / 2 + 280
        palette_start_y = 50
        for i, color in enumerate(COLOR_PALETTE):
            row = i // 8
            col = i % 8
            rect = pygame.Rect(palette_start_x + col * 30, palette_start_y + row * 30, 25, 25)
            pygame.draw.rect(self.screen, color, rect)
            if color == self.team_to_edit.color:
                pygame.draw.rect(self.screen, YELLOW, rect, 2)

        y_header = 110
        x_start_attrs = 350
        draw_text(self.screen, "Jogador", self.fonts['small'], YELLOW, 150, y_header)
        draw_text(self.screen, "POS", self.fonts['small'], YELLOW, x_start_attrs - 50, y_header)
        attr_names = ['ATK', 'DEF', 'STA', 'TEC', 'EXP']
        for i, name in enumerate(attr_names):
            draw_text(self.screen, name, self.fonts['small'], YELLOW, x_start_attrs + i * 80 + 25, y_header)

        for p_idx, player in enumerate(self.team_to_edit.players):
            y_pos = 150 + p_idx * 40
            # Draw Position as a clickable button
            pos_rect = pygame.Rect(x_start_attrs - 75, y_pos, 60, 35)
            draw_modern_button(self.screen, player.position, pos_rect, self.fonts['small'], color=DARK_GRAY)

            # Draw Remove Button
            remove_rect = pygame.Rect(x_start_attrs + len(attr_names) * 80 + 50, y_pos, 35, 35)
            draw_modern_button(self.screen, "X", remove_rect, self.fonts['medium'], color=RED, text_color=WHITE)

            # Draw Inputs
            name_input_index = 1 + p_idx * 6
            if name_input_index < len(self.editor_inputs): self.editor_inputs[name_input_index].draw(self.screen)
            for a_idx, attr in enumerate(attr_names):
                attr_input_index = 1 + p_idx * 6 + 1 + a_idx
                if attr_input_index < len(self.editor_inputs):
                    self.editor_inputs[attr_input_index].rect.x = x_start_attrs + a_idx * 80
                    self.editor_inputs[attr_input_index].draw(self.screen)

        add_player_y = 150 + len(self.team_to_edit.players) * 40
        draw_modern_button(self.screen, "Adicionar Jogador", pygame.Rect(50, add_player_y, 200, 35), self.fonts['small'], color=GREEN)

        # Save and Exit Buttons
        draw_modern_button(self.screen, "Salvar e Sair", pygame.Rect(0,0,250,50), self.fonts['medium'], center_pos=(self.screen.get_width()/2 - 150, self.screen.get_height() - 60), color=GREEN)
        draw_modern_button(self.screen, "Sair sem Salvar", pygame.Rect(0,0,250,50), self.fonts['medium'], center_pos=(self.screen.get_width()/2 + 150, self.screen.get_height() - 60), color=RED)

    def draw_group_stage_hub(self):
        title = f"Fase de Grupos - Rodada {self.current_round + 1}" if self.current_round < 3 else "Fase de Grupos - Finalizada"
        draw_text(self.screen, title, self.fonts['large'], WHITE, self.screen.get_width()/2, 50)
        draw_modern_button(self.screen, "Ver Classificação", pygame.Rect(50, 100, 280, 50), self.fonts['medium'])
        draw_modern_button(self.screen, "Ver Artilharia", pygame.Rect(50, 160, 280, 50), self.fonts['medium'])
        button_text = "Jogar Rodada" if self.current_round < 3 else "Ir para Mata-Mata"
        draw_modern_button(self.screen, button_text, pygame.Rect(self.screen.get_width() - 350, 100, 300, 60), self.fonts['medium'], color=GREEN if self.current_round < 3 else BLUE)

    def draw_round_results(self):
        draw_text(self.screen, f"Resultados da Rodada {self.current_round}", self.fonts['large'], WHITE, self.screen.get_width()/2, 50)
        y_pos = 120
        for i in range(self.revealed_results_count):
            t1, t2, score = self.round_results[i]

            # Render surfaces to get their widths for centering
            text_color1 = get_contrasting_text_color(t1.color)
            team1_surf = self.fonts['medium'].render(t1.name, True, text_color1)
            score_surf = self.fonts['medium'].render(f" {score} ", True, WHITE)
            text_color2 = get_contrasting_text_color(t2.color)
            team2_surf = self.fonts['medium'].render(t2.name, True, text_color2)

            # Padded background rects
            bg_rect1 = team1_surf.get_rect()
            bg_rect1.width += 10
            bg_rect2 = team2_surf.get_rect()
            bg_rect2.width += 10

            total_width = bg_rect1.width + score_surf.get_width() + bg_rect2.width
            x_pos = self.screen.get_width()/2 - total_width/2

            # Draw Team 1 with colored background
            bg_rect1.topleft = (x_pos, y_pos - bg_rect1.height/2)
            pygame.draw.rect(self.screen, t1.color, bg_rect1, border_radius=8)
            self.screen.blit(team1_surf, team1_surf.get_rect(center=bg_rect1.center))
            x_pos += bg_rect1.width

            # Draw Score
            self.screen.blit(score_surf, score_surf.get_rect(left=x_pos, centery=y_pos))
            x_pos += score_surf.get_width()

            # Draw Team 2 with colored background
            bg_rect2.topleft = (x_pos, y_pos - bg_rect2.height/2)
            pygame.draw.rect(self.screen, t2.color, bg_rect2, border_radius=8)
            self.screen.blit(team2_surf, team2_surf.get_rect(center=bg_rect2.center))

            y_pos += 60

        if self.revealed_results_count == len(self.round_results):
            draw_modern_button(self.screen, "Continuar", pygame.Rect(0,0,300,50), self.fonts['medium'], center_pos=(self.screen.get_width()/2, self.screen.get_height() - 80))

    def draw_standings(self):
        draw_text(self.screen, "Classificação da Fase de Grupos", self.fonts['large'], WHITE, self.screen.get_width() / 2, 40)

        num_groups = len(self.groups)
        if num_groups == 0: return

        num_cols = 2
        num_rows = (num_groups + num_cols - 1) // num_cols

        table_width = 580
        col_spacing = 40
        total_width_all_tables = (table_width * num_cols) + (col_spacing * (num_cols - 1))
        start_x_offset = self.screen.get_width() / 2 - total_width_all_tables / 2

        header_items = ["Time", "J", "P", "V", "E", "D", "GP", "GC", "SG"]
        col_widths = [180, 40, 40, 40, 40, 40, 40, 40, 40]

        for i, group in enumerate(self.groups):
            col = i // num_rows
            row = i % num_rows

            table_x = start_x_offset + col * (table_width + col_spacing)
            table_y = 100 + row * (5 * 30 + 20) # 5 rows (header + 4 teams) + spacing

            # Draw Group Header
            group_header_rect = pygame.Rect(table_x, table_y, table_width, 30)
            pygame.draw.rect(self.screen, (80, 80, 80), group_header_rect)
            draw_text(self.screen, group.name, self.fonts['medium'], WHITE, group_header_rect.centerx, group_header_rect.centery)

            # Draw Table Header
            header_y = table_y + 35
            current_x = table_x
            for j, item in enumerate(header_items):
                col_width = col_widths[j]
                draw_text(self.screen, item, self.fonts['small'], YELLOW, current_x + col_width / 2, header_y, align="center")
                current_x += col_width
            pygame.draw.line(self.screen, YELLOW, (table_x, header_y + 15), (table_x + table_width, header_y + 15), 1)

            # Draw Team Rows
            row_y = header_y + 20
            for k, team in enumerate(group.standings):
                # Alternating row colors
                row_color = (40, 40, 40) if k % 2 == 0 else (30, 30, 30)
                row_rect = pygame.Rect(table_x, row_y, table_width, 25)
                pygame.draw.rect(self.screen, row_color, row_rect)

                stats = team.stats
                stats_list = [stats['J'], stats['P'], stats['V'], stats['E'], stats['D'], stats['GP'], stats['GC'], stats['SG']]

                current_x = table_x

                # Team Name Tag
                team_name_text = team.name[:15]
                text_color = get_contrasting_text_color(team.color)
                text_surf = self.fonts['small'].render(team_name_text, True, text_color)

                tag_width = col_widths[0] - 10
                tag_rect = pygame.Rect(current_x + 5, row_y + 2, tag_width, 21)

                pygame.draw.rect(self.screen, team.color, tag_rect, border_radius=5)
                self.screen.blit(text_surf, text_surf.get_rect(center=tag_rect.center))
                current_x += col_widths[0]

                # Stats
                for l, stat in enumerate(stats_list):
                    stat_col_width = col_widths[l+1]
                    # Center the stat text in its column
                    draw_text(self.screen, str(stat), self.fonts['small'], WHITE, current_x + stat_col_width / 2, row_y + 13, align="center")
                    # Move x for the next stat
                    current_x += stat_col_width

                row_y += 25

    def draw_knockout_hub(self):
        if not self.knockout_stages: self.game_state = "main_menu"; return
        stage = list(self.knockout_stages.values())[0]
        draw_text(self.screen, stage.name, self.fonts['large'], WHITE, self.screen.get_width() / 2, 100)
        y_pos, x_offset = 200, self.screen.get_width() / 4

        for i, (t1, t2) in enumerate(stage.matches_tuples):
            x = x_offset if i < len(stage.matches_tuples)/2 else self.screen.get_width() - x_offset
            y = y_pos + (i % (len(stage.matches_tuples)/2)) * 100

            text_color1 = get_contrasting_text_color(t1.color)
            text_surf1 = self.fonts['medium'].render(t1.name, True, text_color1)
            vs_surf = self.fonts['medium'].render(" vs ", True, WHITE)
            text_color2 = get_contrasting_text_color(t2.color)
            text_surf2 = self.fonts['medium'].render(t2.name, True, text_color2)

            bg_rect1 = text_surf1.get_rect()
            bg_rect1.width += 10
            bg_rect2 = text_surf2.get_rect()
            bg_rect2.width += 10

            total_width = bg_rect1.width + vs_surf.get_width() + bg_rect2.width
            current_x = x - total_width / 2

            bg_rect1.topleft = (current_x, y - bg_rect1.height/2)
            pygame.draw.rect(self.screen, t1.color, bg_rect1, border_radius=8)
            self.screen.blit(text_surf1, text_surf1.get_rect(center=bg_rect1.center))
            current_x += bg_rect1.width

            self.screen.blit(vs_surf, vs_surf.get_rect(left=current_x, centery=y))
            current_x += vs_surf.get_width()

            bg_rect2.topleft = (current_x, y - bg_rect2.height/2)
            pygame.draw.rect(self.screen, t2.color, bg_rect2, border_radius=8)
            self.screen.blit(text_surf2, text_surf2.get_rect(center=bg_rect2.center))

            if stage.is_complete:
                score = stage.results.get(t1.name, ("", "--"))[1]
                draw_text(self.screen, f"Resultado: {score}", self.fonts['small'], LIGHT_GRAY, x, y + 40)

        button_text = f"Simular {stage.name}" if not stage.is_complete else "Avançar"
        draw_modern_button(self.screen, button_text, pygame.Rect(0,0,300,60), self.fonts['medium'], center_pos=(self.screen.get_width()/2, self.screen.get_height() - 100))
        draw_modern_button(self.screen, "Ver Artilharia", pygame.Rect(0,0,250,50), self.fonts['medium'], center_pos=(self.screen.get_width()/2, self.screen.get_height() - 170))

    def draw_winner_screen(self):
        if self.winner:
            draw_text(self.screen, "O CAMPEÃO É", self.fonts['large'], GOLD, self.screen.get_width()/2, 300)
            text_color = get_contrasting_text_color(self.winner.color)
            draw_modern_button(self.screen, self.winner.name.upper(), pygame.Rect(0,0,500,80), self.fonts['large'], center_pos=(self.screen.get_width()/2, 380), color=self.winner.color, text_color=text_color, border_color=GOLD)
        draw_modern_button(self.screen, "Voltar ao Menu", pygame.Rect(0,0,300,60), self.fonts['medium'], center_pos=(self.screen.get_width()/2, self.screen.get_height() - 100))

    def draw_live_round_screen(self):
        draw_text(self.screen, "Simulação da Rodada", self.fonts['large'], WHITE, self.screen.get_width() / 2, 50)

        num_matches = len(self.upcoming_matches)
        if num_matches == 0:
            draw_text(self.screen, "Nenhuma partida agendada.", self.fonts['medium'], WHITE, self.screen.get_width() / 2, 200)
            return

        cols = 2
        rows = (num_matches + cols - 1) // cols

        col_width = self.screen.get_width() // cols

        human_teams = self.player1_teams + self.player2_teams

        for i, (t1, t2) in enumerate(self.upcoming_matches):
            col = i // rows
            row = i % rows

            x_center = col * col_width + col_width // 2
            y_pos = 150 + row * 80

            # Highlight human player matches
            is_human_match = t1 in human_teams or t2 in human_teams
            if is_human_match:
                highlight_rect = pygame.Rect(x_center - 250, y_pos - 30, 500, 60)
                pygame.draw.rect(self.screen, (50, 50, 80), highlight_rect, border_radius=15)
                pygame.draw.rect(self.screen, BLUE, highlight_rect, 2, border_radius=15)


            score = self.live_scores.get((t1.name, t2.name), "---")

            # Render surfaces to get their widths for centering
            text_color1 = get_contrasting_text_color(t1.color)
            team1_surf = self.fonts['medium'].render(t1.name, True, text_color1)
            score_surf = self.fonts['medium'].render(f" {score} ", True, WHITE)
            text_color2 = get_contrasting_text_color(t2.color)
            team2_surf = self.fonts['medium'].render(t2.name, True, text_color2)

            # Padded background rects
            bg_rect1 = team1_surf.get_rect()
            bg_rect1.width += 20
            bg_rect1.height += 5
            bg_rect2 = team2_surf.get_rect()
            bg_rect2.width += 20
            bg_rect2.height += 5

            total_width = bg_rect1.width + score_surf.get_width() + bg_rect2.width
            x_pos = x_center - total_width/2

            # Draw Team 1 with colored background
            bg_rect1.topleft = (x_pos, y_pos - bg_rect1.height/2)
            pygame.draw.rect(self.screen, t1.color, bg_rect1, border_radius=8)
            self.screen.blit(team1_surf, team1_surf.get_rect(center=bg_rect1.center))
            x_pos += bg_rect1.width

            # Draw Score
            self.screen.blit(score_surf, score_surf.get_rect(left=x_pos, centery=y_pos))
            x_pos += score_surf.get_width()

            # Draw Team 2 with colored background
            bg_rect2.topleft = (x_pos, y_pos - bg_rect2.height/2)
            pygame.draw.rect(self.screen, t2.color, bg_rect2, border_radius=8)
            self.screen.blit(team2_surf, team2_surf.get_rect(center=bg_rect2.center))

        # --- Draw Clock ---
        minutes = int(self.simulation_time)
        half = "1ºT" if minutes < 20 else "2ºT"
        display_minutes = minutes if minutes < 20 else minutes - 20
        clock_text = f"{half} - {display_minutes:02d}:00"
        if not self.simulation_running and self.simulation_time >= 40:
             clock_text = "FIM DE JOGO"

        draw_text(self.screen, clock_text, self.fonts['large'], YELLOW, self.screen.get_width() / 2, 90)

        # --- Draw Controls ---
        # Speed buttons
        speed_1x_rect = pygame.Rect(0,0,60,40); speed_1x_rect.center = (self.screen.get_width()/2 - 70, self.screen.get_height() - 150)
        color_1x = GREEN if self.simulation_speed == 1 else DARK_GRAY
        draw_modern_button(self.screen, "1x", speed_1x_rect, self.fonts['medium'], color=color_1x)

        speed_2x_rect = pygame.Rect(0,0,60,40); speed_2x_rect.center = (self.screen.get_width()/2, self.screen.get_height() - 150)
        color_2x = GREEN if self.simulation_speed == 2 else DARK_GRAY
        draw_modern_button(self.screen, "2x", speed_2x_rect, self.fonts['medium'], color=color_2x)

        speed_4x_rect = pygame.Rect(0,0,60,40); speed_4x_rect.center = (self.screen.get_width()/2 + 70, self.screen.get_height() - 150)
        color_4x = GREEN if self.simulation_speed == 4 else DARK_GRAY
        draw_modern_button(self.screen, "4x", speed_4x_rect, self.fonts['medium'], color=color_4x)

        # Skip/Continue button
        action_rect = pygame.Rect(0,0,300,50); action_rect.center = (self.screen.get_width()/2, self.screen.get_height() - 80)
        button_text = "Pular para o Fim" if self.simulation_running else "Continuar"
        draw_modern_button(self.screen, button_text, action_rect, self.fonts['medium'])

        # --- Draw Goal Feed ---
        feed_y_start = self.screen.get_height() - 220
        for i, message in enumerate(self.goal_feed):
            y = feed_y_start + i * 28
            alpha = 255 - (i * 40) # Fade out older messages

            text_surf = self.fonts['medium'].render(message, True, GOLD)
            text_surf.set_alpha(alpha)

            bg_rect = text_surf.get_rect(center=(self.screen.get_width()/2, y))
            bg_rect.inflate_ip(20, 10)

            bg_surf = pygame.Surface(bg_rect.size, pygame.SRCALPHA)
            bg_surf.fill((10,10,10, 180 - (i*30)))

            self.screen.blit(bg_surf, bg_rect.topleft)
            self.screen.blit(text_surf, text_surf.get_rect(center=bg_rect.center))

    def draw_top_scorers_screen(self):
        draw_text(self.screen, "Artilharia do Campeonato", self.fonts['large'], WHITE, self.screen.get_width() / 2, 50)

        if not self.top_scorers:
            draw_text(self.screen, "Nenhum gol marcado ainda.", self.fonts['medium'], LIGHT_GRAY, self.screen.get_width() / 2, 200)
        else:
            # Sort players by goals, then by name
            sorted_scorers = sorted(self.top_scorers.items(), key=lambda item: (-item[1], item[0]))

            y_pos = 120
            for i, (name, goals) in enumerate(sorted_scorers[:20]): # Show top 20
                # Find player's team for context
                player_team = "N/A"
                for team in self.all_teams:
                    if any(p.name == name for p in team.players):
                        player_team = team.country_code
                        break

                rank = f"{i+1}."
                player_info = f"{name} ({player_team})"
                goal_text = f"{goals} Gols"

                draw_text(self.screen, rank, self.fonts['medium'], GOLD, 150, y_pos, align="topleft")
                draw_text(self.screen, player_info, self.fonts['medium'], WHITE, 220, y_pos, align="topleft")
                draw_text(self.screen, goal_text, self.fonts['medium'], WHITE, self.screen.get_width() - 150, y_pos, align="topright")

                y_pos += 35

        draw_modern_button(self.screen, "Voltar", pygame.Rect(0,0,200,50), self.fonts['medium'], center_pos=(self.screen.get_width()/2, self.screen.get_height() - 60))


    def handle_lineup_screen_events(self):
        team = self.player_team_to_manage
        if not team:
            self.game_state = "main_menu" # Failsafe
            return

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = event.pos

                # Check clicks on Bench players
                bench_x = 100
                for i, player in enumerate(list(team.bench)):
                    player_rect = pygame.Rect(bench_x, 150 + i * 45, 500, 40)
                    if player_rect.collidepoint(pos):
                        if player.games_injured > 0:
                            self.show_message(f"{player.name} está lesionado!", 2)
                        elif len(team.lineup) < 5:
                            team.lineup.append(player)
                            team.bench.pop(i)
                        else:
                            self.show_message("Time titular já está completo (5 jogadores)!", 2)
                        return

                # Check clicks on Lineup players
                lineup_x = 680
                for i, player in enumerate(list(team.lineup)):
                    player_rect = pygame.Rect(lineup_x, 150 + i * 45, 500, 40)
                    if player_rect.collidepoint(pos):
                        team.bench.append(player)
                        team.lineup.pop(i)
                        return

                # Check Confirm button
                if len(team.lineup) == 5:
                    confirm_rect = pygame.Rect(0,0,300,60)
                    confirm_rect.center = (self.screen.get_width()/2, self.screen.get_height() - 80)
                    if confirm_rect.collidepoint(pos):
                        self.process_next_in_lineup_queue()

    def draw_lineup_screen(self):
        team = self.player_team_to_manage
        if not team:
            self.game_state = "main_menu" # Failsafe
            return

        draw_text(self.screen, f"Escale seu Time: {team.name}", self.fonts['large'], WHITE, self.screen.get_width() / 2, 50)

        draw_text(self.screen, "Reservas", self.fonts['medium'], YELLOW, 350, 110, align="center")
        draw_text(self.screen, f"Titulares ({len(team.lineup)}/5)", self.fonts['medium'], YELLOW, 930, 110, align="center")

        # Draw Bench Players
        bench_x = 100
        for i, player in enumerate(team.bench):
            player_rect = pygame.Rect(bench_x, 150 + i * 45, 500, 40)
            button_color = DARK_GRAY if player.games_injured == 0 else (80, 20, 20)
            text = f"{player.name} ({player.position}) - OVR: {player.get_overall()}"
            if player.games_injured > 0:
                text += " (Lesionado)"
            draw_modern_button(self.screen, text, player_rect, self.fonts['small'], color=button_color)

        # Draw Lineup Players
        lineup_x = 680
        for i, player in enumerate(team.lineup):
            player_rect = pygame.Rect(lineup_x, 150 + i * 45, 500, 40)
            draw_modern_button(self.screen, f"{player.name} ({player.position}) - OVR: {player.get_overall()}", player_rect, self.fonts['small'], color=GREEN)

        # Draw Confirm Button
        lineup_is_valid = len(team.lineup) == 5
        button_color = GREEN if lineup_is_valid else GRAY
        border_color = WHITE if lineup_is_valid else LIGHT_GRAY
        text_color = WHITE if lineup_is_valid else LIGHT_GRAY

        confirm_rect = pygame.Rect(0,0,300,60)
        confirm_rect.center = (self.screen.get_width()/2, self.screen.get_height() - 80)

        draw_modern_button(self.screen, "Confirmar e Jogar", confirm_rect, self.fonts['medium'], color=button_color, text_color=text_color, border_color=border_color)

        if not lineup_is_valid:
            draw_text(self.screen, "Você precisa escalar 5 titulares", self.fonts['small'], RED, self.screen.get_width()/2, self.screen.get_height() - 35, align="center")




def get_contrasting_text_color(bg_color):
    brightness = (bg_color[0] * 299 + bg_color[1] * 587 + bg_color[2] * 114) / 1000
    return BLACK if brightness > 128 else WHITE

def draw_text(surface, text, font, color, x, y, align="center"):
    if not text or not font: return
    text_surface = font.render(text, True, color)
    text_rect = text_surface.get_rect()
    setattr(text_rect, align, (x, y))
    surface.blit(text_surface, text_rect)

def draw_modern_button(surface, text, rect, font, center_pos=None, color=DARK_GRAY, text_color=WHITE, border_color=GRAY):
    if center_pos: rect.center = center_pos
    pygame.draw.rect(surface, color, rect, border_radius=12)
    pygame.draw.rect(surface, border_color, rect, 2, border_radius=12)
    draw_text(surface, text, font, text_color, rect.centerx, rect.centery)

def create_gradient_surface(width, height):
    surface = pygame.Surface((width, height))
    for y in range(height):
        r = int(10 * (1 - y/height) + 30 * y/height); g = int(20 * (1 - y/height) + 50 * y/height); b = int(40 * (1 - y/height) + 70 * y/height)
        pygame.draw.line(surface, (r, g, b), (0, y), (width, y))
    return surface

def main():
    pygame.init()
    screen = pygame.display.set_mode((1280, 800))
    pygame.display.set_caption("Copa do Mundo de Futsal")
    clock = pygame.time.Clock()
    try: fonts = {'small': pygame.font.Font(None, 24), 'medium': pygame.font.Font(None, 32), 'large': pygame.font.Font(None, 52)}
    except pygame.error: print("Erro ao carregar fonte."); fonts = {}
    background = create_gradient_surface(screen.get_width(), screen.get_height())
    game = WorldCup(screen, clock, fonts, background)
    game.run()

if __name__ == '__main__':
    try: main()
    except Exception: traceback.print_exc(); input("\nPressione ENTER para fechar...")
    finally: pygame.quit(); sys.exit()
