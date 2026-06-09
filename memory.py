import sqlite3
import json
from datetime import datetime

DB_NAME = 'polymarket_ai.db'

def init_db():
    conn = sqlite3.connect(DB_NAME)
    try:
        c = conn.cursor()

        # Tabelul principal de predictii
        c.execute('''
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            market_id TEXT,
            market_question TEXT,
            news_analyzed TEXT,
            bot_probability REAL,
            market_price REAL,
            edge REAL,
            confidence_score REAL,
            bet_amount REAL,
            direction TEXT,
            reasoning TEXT,
            agents_report TEXT,
            timestamp TEXT,
            resolved INTEGER DEFAULT 0,
            resolution REAL,
            pnl REAL,
            reflection TEXT
        )
        ''')

        # Tabelul de lectii invatate
        c.execute('''
            CREATE TABLE IF NOT EXISTS lessons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lesson TEXT,
                market_type TEXT,
                timestamp TEXT
            )
        ''')

        # Tabelul whitelist/blacklist
        c.execute('''
            CREATE TABLE IF NOT EXISTS market_types (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                market_type TEXT UNIQUE,
                wins INTEGER DEFAULT 0,
                losses INTEGER DEFAULT 0,
                total_pnl REAL DEFAULT 0,
                status TEXT DEFAULT 'neutral'
            )
        ''')

        # Tabelul jurnal narativ
        c.execute('''
            CREATE TABLE IF NOT EXISTS journal (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT UNIQUE,
                narrative TEXT,
                markets_analyzed INTEGER,
                trades_made INTEGER,
                wins INTEGER,
                losses INTEGER,
                daily_pnl REAL
            )
        ''')

        # ============================================
        # INDEXURI PENTRU PERFORMANTA
        # ============================================
        # Index pe market_id - folosit la update_resolution si cautari
        c.execute('''
            CREATE INDEX IF NOT EXISTS idx_predictions_market_id
            ON predictions(market_id)
        ''')

        # Index pe resolved - folosit la get_stats (filtram WHERE resolved=1)
        c.execute('''
            CREATE INDEX IF NOT EXISTS idx_predictions_resolved
            ON predictions(resolved)
        ''')

        # Index compus market_id + resolved - cel mai folosit pattern
        c.execute('''
            CREATE INDEX IF NOT EXISTS idx_predictions_market_resolved
            ON predictions(market_id, resolved)
        ''')

        # Index pe timestamp - pentru query-uri cronologice si daily PnL
        c.execute('''
            CREATE INDEX IF NOT EXISTS idx_predictions_timestamp
            ON predictions(timestamp)
        ''')

        # Index pe resolved + pnl - pentru statistici rapide
        c.execute('''
            CREATE INDEX IF NOT EXISTS idx_predictions_resolved_pnl
            ON predictions(resolved, pnl)
        ''')

        # Index pe lessons market_type - pentru cautare lectii per tip
        c.execute('''
            CREATE INDEX IF NOT EXISTS idx_lessons_market_type
            ON lessons(market_type)
        ''')

        # Index pe lessons timestamp - pentru ORDER BY timestamp DESC
        c.execute('''
            CREATE INDEX IF NOT EXISTS idx_lessons_timestamp
            ON lessons(timestamp)
        ''')

        # Index pe journal date - pentru cautare rapida pe zi
        c.execute('''
            CREATE INDEX IF NOT EXISTS idx_journal_date
            ON journal(date)
        ''')

        conn.commit()
        print("Memory initialized successfully (with optimized indexes)")
    finally:
        conn.close()

def save_prediction(market_id, market_question, news, bot_prob,
                   market_price, confidence, bet_amount, direction,
                   reasoning, agents_report):
    conn = sqlite3.connect(DB_NAME)
    try:
        c = conn.cursor()
        edge = bot_prob - market_price
        c.execute('''
            INSERT INTO predictions
            (market_id, market_question, news_analyzed, bot_probability,
             market_price, edge, confidence_score, bet_amount, direction,
             reasoning, agents_report, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            market_id, market_question, json.dumps(news),
            bot_prob, market_price, edge, confidence,
            bet_amount, direction, reasoning,
            json.dumps(agents_report), datetime.now().isoformat()
        ))
        conn.commit()
    finally:
        conn.close()

def save_lesson(lesson, market_type):
    conn = sqlite3.connect(DB_NAME)
    try:
        c = conn.cursor()
        c.execute('''
            INSERT INTO lessons (lesson, market_type, timestamp)
            VALUES (?, ?, ?)
        ''', (lesson, market_type, datetime.now().isoformat()))
        conn.commit()
    finally:
        conn.close()

def update_resolution(market_id, resolution, pnl, reflection):
    conn = sqlite3.connect(DB_NAME)
    try:
        c = conn.cursor()
        c.execute('''
            UPDATE predictions
            SET resolved = 1, resolution = ?, pnl = ?, reflection = ?
            WHERE market_id = ? AND resolved = 0
        ''', (resolution, pnl, reflection, market_id))
        conn.commit()
    finally:
        conn.close()

def save_journal(narrative, markets_analyzed, trades_made, wins, losses, daily_pnl):
    conn = sqlite3.connect(DB_NAME)
    try:
        c = conn.cursor()
        today = datetime.now().strftime('%Y-%m-%d')
        c.execute('''
            INSERT OR REPLACE INTO journal
            (date, narrative, markets_analyzed, trades_made, wins, losses, daily_pnl)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (today, narrative, markets_analyzed, trades_made, wins, losses, daily_pnl))
        conn.commit()
    finally:
        conn.close()

def get_lessons(market_type=None):
    conn = sqlite3.connect(DB_NAME)
    try:
        c = conn.cursor()
        if market_type:
            c.execute('SELECT lesson FROM lessons WHERE market_type = ? ORDER BY timestamp DESC LIMIT 10', (market_type,))
        else:
            c.execute('SELECT lesson FROM lessons ORDER BY timestamp DESC LIMIT 20')
        lessons = [row[0] for row in c.fetchall()]
        return lessons
    finally:
        conn.close()

def get_open_trades():
    """Obține toate trade-urile deschise (nerezolvate)."""
    conn = sqlite3.connect(DB_NAME)
    try:
        c = conn.cursor()

        c.execute('''
            SELECT market_id, market_question, bet_amount, direction, timestamp
            FROM predictions
            WHERE resolution IS NULL
            ORDER BY timestamp DESC
        ''')

        rows = c.fetchall()

        trades = []
        for row in rows:
            trades.append({
                'market_id': row[0],
                'market_question': row[1],
                'bet_amount': row[2],
                'direction': row[3],
                'timestamp': row[4]
            })

        return trades
    finally:
        conn.close()

def get_stats():
    """
    Returneaza statistici complete inclusiv pierderi consecutive.
    Foloseste indexurile pe resolved si pnl pentru performanta.
    """
    conn = sqlite3.connect(DB_NAME)
    try:
        c = conn.cursor()

        # Statistici de baza
        c.execute('''
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as wins,
                SUM(CASE WHEN pnl < 0 THEN 1 ELSE 0 END) as losses,
                SUM(pnl) as total_pnl
            FROM predictions WHERE resolved = 1
        ''')
        row = c.fetchone()

        # Calculam pierderi consecutive (ultimele trade-uri)
        c.execute('''
            SELECT pnl FROM predictions
            WHERE resolved = 1
            ORDER BY timestamp DESC
            LIMIT 20
        ''')
        recent_pnls = [r[0] for r in c.fetchall()]

        consecutive_losses = 0
        for pnl in recent_pnls:
            if pnl is not None and pnl < 0:
                consecutive_losses += 1
            else:
                break

        return {
            'total': row[0] or 0,
            'wins': row[1] or 0,
            'losses': row[2] or 0,
            'total_pnl': row[3] or 0,
            'consecutive_losses': consecutive_losses
        }
    finally:
        conn.close()

def get_daily_pnl():
    """
    Returneaza PnL-ul de azi. Foloseste indexul pe timestamp.
    """
    conn = sqlite3.connect(DB_NAME)
    try:
        c = conn.cursor()
        today = datetime.now().strftime('%Y-%m-%d')

        c.execute('''
            SELECT COALESCE(SUM(pnl), 0)
            FROM predictions
            WHERE resolved = 1 AND timestamp LIKE ?
        ''', (f'{today}%',))

        result = c.fetchone()[0]
        return result or 0.0
    finally:
        conn.close()

if __name__ == "__main__":
    init_db()
    stats = get_stats()
    daily = get_daily_pnl()
    print(f"Statistics: {stats}")
    print(f"📅 PnL azi: ${daily:.2f}")
    print(f"🔄 Pierderi consecutive: {stats['consecutive_losses']}")
