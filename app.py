from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3

app = Flask(__name__)
app.secret_key = 'pubg_thai_esports_secret_key'

def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

# Dashboard / Index Route
@app.route('/')
def index():
    conn = get_db_connection()
    total_teams = conn.execute('SELECT COUNT(*) FROM teams').fetchone()[0]
    total_players = conn.execute('SELECT COUNT(*) FROM players').fetchone()[0]
    total_tournaments = conn.execute('SELECT COUNT(*) FROM tournaments').fetchone()[0]
    total_prize = conn.execute('SELECT SUM(prize_earned) FROM match_results').fetchone()[0] or 0

    results = conn.execute('''
        SELECT r.result_id, t.team_name, t.country, tour.tournament_name, tour.tier, tour.game_name, r.rank_position, r.prize_earned
        FROM match_results r
        JOIN teams t ON r.team_id = t.team_id
        JOIN tournaments tour ON r.tournament_id = tour.tournament_id
        ORDER BY r.prize_earned DESC
    ''').fetchall()

    team_prizes = conn.execute('''
        SELECT t.team_name, SUM(r.prize_earned) as total_team_prize, COUNT(r.result_id) as wins
        FROM teams t
        JOIN match_results r ON t.team_id = r.team_id
        GROUP BY t.team_id
        ORDER BY total_team_prize DESC
    ''').fetchall()
    
    conn.close()
    return render_template('index.html', 
                           total_teams=total_teams, 
                           total_players=total_players, 
                           total_tournaments=total_tournaments, 
                           total_prize=total_prize,
                           results=results,
                           team_prizes=team_prizes)

# Players List (Read)
@app.route('/players')
def players():
    conn = get_db_connection()
    search = request.args.get('search', '')
    if search:
        players_list = conn.execute('''
            SELECT p.player_id, p.nickname, p.real_name, p.role, t.team_name, t.country
            FROM players p
            JOIN teams t ON p.team_id = t.team_id
            WHERE p.nickname LIKE ? OR p.real_name LIKE ? OR t.team_name LIKE ?
            ORDER BY p.player_id ASC
        ''', (f'%{search}%', f'%{search}%', f'%{search}%')).fetchall()
    else:
        players_list = conn.execute('''
            SELECT p.player_id, p.nickname, p.real_name, p.role, t.team_name, t.country
            FROM players p
            JOIN teams t ON p.team_id = t.team_id
            ORDER BY p.player_id ASC
        ''').fetchall()
    conn.close()
    return render_template('players.html', players=players_list, search=search)

# Add Player (Create)
@app.route('/players/add', methods=['GET', 'POST'])
def add_player():
    conn = get_db_connection()
    if request.method == 'POST':
        nickname = request.form['nickname']
        real_name = request.form['real_name']
        role = request.form['role']
        team_id = request.form['team_id']
        
        conn.execute('INSERT INTO players (nickname, real_name, role, team_id) VALUES (?, ?, ?, ?)',
                     (nickname, real_name, role, team_id))
        conn.commit()
        conn.close()
        flash('เพิ่มข้อมูลนักแข่งทีมไทยเรียบร้อยแล้ว!', 'success')
        return redirect(url_for('players'))
        
    teams = conn.execute('SELECT * FROM teams').fetchall()
    conn.close()
    return render_template('add_player.html', teams=teams)

# Edit Player (Update)
@app.route('/players/edit/<int:id>', methods=['GET', 'POST'])
def edit_player(id):
    conn = get_db_connection()
    player = conn.execute('SELECT * FROM players WHERE player_id = ?', (id,)).fetchone()
    
    if request.method == 'POST':
        nickname = request.form['nickname']
        real_name = request.form['real_name']
        role = request.form['role']
        team_id = request.form['team_id']
        
        conn.execute('''
            UPDATE players 
            SET nickname = ?, real_name = ?, role = ? , team_id = ?
            WHERE player_id = ?
        ''', (nickname, real_name, role, team_id, id))
        conn.commit()
        conn.close()
        flash('อัปเดตข้อมูลนักแข่งสำเร็จ!', 'success')
        return redirect(url_for('players'))
        
    teams = conn.execute('SELECT * FROM teams').fetchall()
    conn.close()
    return render_template('edit_player.html', player=player, teams=teams)

# Delete Player (Delete)
@app.route('/players/delete/<int:id>', methods=['POST'])
def delete_player(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM players WHERE player_id = ?', (id,))
    conn.commit()
    conn.close()
    flash('ลบข้อมูลนักแข่งออกจากระบบเรียบร้อยแล้ว!', 'danger')
    return redirect(url_for('players'))

if __name__ == '__main__':
    app.run(debug=True)
