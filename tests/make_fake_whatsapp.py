"""Makes a pretend WhatsApp chat database for the automatic Mac test (tests/mac_test.sh).

It has the same tables and columns the PA reads from WhatsApp desktop's ChatStorage.sqlite on a Mac
(ZWACHATSESSION, ZWAMESSAGE), with 4 made-up one-to-one chats and 1 group that must be ignored:
  Test Client One    they sent last           Test Client Three   unread (counts as their turn)
  Test Client Two    the adviser sent last    Test Client Four    the adviser sent last
No real names, numbers or messages.

  python tests/make_fake_whatsapp.py <path/ChatStorage.sqlite>
"""
import sqlite3, sys, os, datetime

path = sys.argv[1]
os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
if os.path.exists(path):
    os.remove(path)
apple = datetime.datetime(2001, 1, 1)
now = (datetime.datetime.now() - apple).total_seconds()
day = 86400

con = sqlite3.connect(path)
c = con.cursor()
c.execute("""CREATE TABLE ZWACHATSESSION (Z_PK INTEGER PRIMARY KEY, ZPARTNERNAME TEXT, ZCONTACTJID TEXT,
             ZSESSIONTYPE INTEGER, ZREMOVED INTEGER, ZUNREADCOUNT INTEGER)""")
c.execute("""CREATE TABLE ZWAMESSAGE (Z_PK INTEGER PRIMARY KEY, ZCHATSESSION INTEGER, ZISFROMME INTEGER,
             ZMESSAGEDATE REAL, ZMESSAGETYPE INTEGER, ZTEXT TEXT)""")
USER, GROUP = "@s.whatsapp.net", "@g.us"   # WhatsApp chat ids end like this
chats = [  # pk, name, jid, type, removed, unread
    (1, "Test Client One", "6590000001" + USER, 0, 0, 0),
    (2, "Test Client Two", "6590000002" + USER, 0, 0, 0),
    (3, "Test Client Three", "6590000003" + USER, 0, 0, 2),
    (4, "Test Client Four", "6590000004" + USER, 0, 0, 0),
    (5, "Test Group", "120363000000000000" + GROUP, 1, 0, 0),
]
c.executemany("INSERT INTO ZWACHATSESSION VALUES (?,?,?,?,?,?)", chats)
msgs = [  # chat, from me, days ago, type
    (1, 1, 5, 0), (1, 0, 1, 0),            # One: adviser, then client last  -> their turn
    (2, 0, 6, 0), (2, 1, 2, 0),            # Two: client, then adviser last  -> waiting
    (3, 1, 9, 0), (3, 0, 3, 0),            # Three: unread                   -> their turn
    (4, 0, 20, 0), (4, 1, 15, 0), (4, 0, 14, 6),  # Four: a system notice (type 6) after the adviser's message is skipped
    (5, 0, 0, 0),                          # group: ignored
]
for i, (chat, me, ago, typ) in enumerate(msgs, 1):
    c.execute("INSERT INTO ZWAMESSAGE VALUES (?,?,?,?,?,?)", (i, chat, me, now - ago * day, typ, "test"))
con.commit()
con.close()
print(f"fake WhatsApp database: {path} (4 chats + 1 group)")
