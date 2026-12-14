import os, sqlite3, time, secrets
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

ROOT=os.path.dirname(os.path.abspath(__file__))
DB=os.environ.get("DATABASE_PATH", os.path.join(ROOT,"instance","odyssey.db"))
os.makedirs(os.path.dirname(DB),exist_ok=True)
def local_session_secret():
 path=os.path.join(ROOT,"instance",".flask_secret")
 os.makedirs(os.path.dirname(path),exist_ok=True)
 try:
  with open(path,"x",encoding="utf-8") as f: f.write(secrets.token_urlsafe(48))
 except FileExistsError:
  pass
 with open(path,encoding="utf-8") as f: secret=f.read().strip()
 if not secret: raise RuntimeError("The local Flask secret file is empty. Remove it and restart the app.")
 return secret
SESSION_SECRET=os.environ.get("SECRET_KEY") or local_session_secret()
app=Flask(__name__)
app.secret_key=SESSION_SECRET
app.config.update(SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE","0")=="1")
TEAMS=[("Team 1","3rd Year A"),("Team 2","3rd Year B"),("Team 3","2nd Year A"),
       ("Team 4","2nd Year B"),("Team 5","1st Year A"),("Team 6","1st Year B")]
FILE_COUNT=7
QUESTIONS_PER_FILE=4
TOTAL_QUESTIONS=FILE_COUNT*QUESTIONS_PER_FILE
LEGACY_QUESTION_COUNT=7*7*QUESTIONS_PER_FILE
QUESTION_BANK_VERSION="10"
TEAM_QUESTION_ORDERS=(
 (1,2,3,4),
 (2,3,4,1),
 (2,1,3,4),
 (3,2,1,4),
 (3,4,2,1),
 (4,1,3,2))
LEGACY_SAMPLES=[
("BOOT SEQUENCE","What does CPU stand for?","central processing unit","TECHNICAL"),
("DEBUG THE LOGIC","What is the output of: print(3 * 4 + 2)?","14","CODING"),
("BINARY GATE","Convert binary 1010 to decimal.","10","LOGIC"),
("HTML LOCK","Which HTML tag creates a hyperlink?","a","WEB"),
("PYTHON CHECK","Which Python keyword defines a function?","def","CODING"),
("DATABASE VAULT","What does SQL stand for?","structured query language","DATABASE"),
("FINAL ACCESS","What is the hexadecimal value of decimal 15?","f","FINAL")]
QUESTION_BANK=[
 ("Computer_Fundamentals.txt","COMPUTER FUNDAMENTALS",[
  ("Input Device","Which device is commonly used to move the pointer and click items on a computer screen?","Mouse"),
  ("Volatile Memory","Which type of computer memory loses its data when the power is turned off?","RAM"),
  ("CPU Arithmetic Unit","Which part of the CPU performs arithmetic and logical operations?","ALU"),
  ("USB Full Form","What does USB stand for?","Universal Serial Bus")]),
 ("Logic_Gates.txt","LOGIC GATES",[
  ("Gate Diagram 1","Study the logic-gate diagram. Name the gate shown.","AND"),
  ("Gate Diagram 2","Study the logic-gate diagram. Name the gate shown.","XOR"),
  ("Gate Diagram 3","Study the logic-gate diagram. Name the gate shown.","NAND"),
  ("Gate Diagram 4","Study the logic-gate diagram. Name the gate shown.","XNOR")]),
 ("Binary_Number_System.txt","BINARY NUMBER SYSTEM",[
  ("Binary To Decimal","Convert binary 101101 to decimal.","45"),
  ("Decimal To Binary","Convert decimal 25 to binary.","11001"),
  ("Eight-Bit Binary","Write decimal 77 as an 8-bit binary number.","01001101"),
  ("Unsigned Binary","Convert unsigned binary 11110000 to decimal.","240")]),
 ("Python_Programming.txt","PYTHON CODING",[
  ("Python Integer Output","Find the output of this Python code: a = 17; b = 5; print(a // b + a % b)","5"),
  ("Python List Output","Find the output of this Python code: nums = [3, 5, 7]; nums[1] = nums[0] + nums[2]; print(nums[1])","10"),
  ("Python Sum Output","Find the output of this Python code: print(sum(n * 2 for n in range(1, 5)))","20"),
  ("Python String Output","Find the output of this Python code: word = \"CODE\"; print(word[1:] + word[:1])","ODEC")]),
 ("C_Programming.txt","C CODING",[
  ("C Integer Output","Find the output of this C code (assume stdio.h is included): int main(void) { int a = 17, b = 5; printf(\"%d\", a / b + a % b); return 0; }","5"),
  ("C Loop Output","Find the output of this C code (assume stdio.h is included): int main(void) { int sum = 0; for (int i = 1; i <= 4; i++) sum += i * 2; printf(\"%d\", sum); return 0; }","20"),
  ("C Swap Output","Find the output of this C code (assume stdio.h is included): int main(void) { int a = 6, b = 9, temp = a; a = b; b = temp; printf(\"%d %d\", a, b); return 0; }","9 6"),
  ("C Array Output","Find the output of this C code (assume stdio.h is included): int main(void) { int n[] = {2, 4, 6, 8}; printf(\"%d\", n[1] + n[3] / 2); return 0; }","8")]),
 ("Coding_Decoding_Number_Prediction.txt","CODING AND NUMBER PREDICTION",[
  ("Letter Shift","If each letter moves 1 place forward, how is BOOK written?","CPPL"),
  ("Letter Values","If A = 1, B = 2, C = 3 and so on, and BAD = 7, what is FACE?","15"),
  ("Number Pattern","Find the next number: 5, 10, 17, 26, 37, ?","50"),
  ("Doubling Pattern","Find the next number: 3, 7, 15, 31, 63, ?","127")]),
 ("Final_Puzzle_Challenge.txt","FINAL PUZZLE CHALLENGE",[
  ("Bus Passengers","A bus starts with 20 passengers. At the first stop, 8 get off and 5 get on. At the second, 6 get off and 10 get on. At the third, 9 get off and 3 get on. How many passengers are on the bus now?","15"),
  ("Shopping Change","Meena has Rs. 500. She buys 3 notebooks costing Rs. 40 each, 2 pens costing Rs. 15 each and one school bag costing Rs. 250. How much money does she have left?","Rs. 100"),
  ("River Crossing Puzzle","Get the farmer, fox, goat, and cabbage across the river. The boat carries the farmer and at most one item. Do not leave the fox alone with the goat or the goat alone with the cabbage. Select an item or cross alone, then press Cross River. Move everyone safely to the right bank.","SOLVED"),
  ("Treasure Hunt","Find the hidden treasure on the 4-by-4 map. You get two wrong picks. Each miss gives a compass direction pointing toward the treasure. If both picks are wrong, reset for a new map.","FOUND")])
]
def conn():
 c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row; return c
def hash_answer(answer):
 normalized=" ".join((answer or "").strip().lower().split())
 return generate_password_hash(normalized,method="pbkdf2:sha256:200000")
def is_previous_sample(row,file_num,question_num):
 if question_num==1:
  title,prompt,_,_=LEGACY_SAMPLES[file_num-1]
  return row["title"]==title and row["prompt"]==prompt
 left=file_num*10+question_num
 right=file_num+question_num
 return (row["title"]==f"Sample question {question_num}" and
         row["prompt"]==f"Sample question: What is {left} + {right}?")
def init():
 c=conn()
 c.executescript("""CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS teams(id INTEGER PRIMARY KEY, name TEXT UNIQUE, cls TEXT, code_hash TEXT,
 started REAL, completed REAL, current INTEGER DEFAULT 1,pending_key TEXT);
 CREATE TABLE IF NOT EXISTS challenges(id INTEGER PRIMARY KEY,title TEXT,prompt TEXT,answer_hash TEXT,category TEXT,
 folder_num INTEGER,file_num INTEGER,question_num INTEGER);
 CREATE TABLE IF NOT EXISTS attempts(id INTEGER PRIMARY KEY,team_id INTEGER,challenge_id INTEGER,at REAL,correct INTEGER);""")
 challenge_columns={row["name"] for row in c.execute("PRAGMA table_info(challenges)")}
 for column in ("folder_num","file_num","question_num"):
  if column not in challenge_columns:
   c.execute(f"ALTER TABLE challenges ADD COLUMN {column} INTEGER")
 team_columns={row["name"] for row in c.execute("PRAGMA table_info(teams)")}
 for column,definition in (("pending_key","TEXT"),("red_flag_count","INTEGER DEFAULT 0"),("last_red_flag","REAL")):
  if column not in team_columns:
   c.execute(f"ALTER TABLE teams ADD COLUMN {column} {definition}")
 if not c.execute("SELECT 1 FROM settings WHERE k='admin_hash'").fetchone():
  admin_password=os.environ.get("ADMIN_PASSWORD")
  if not admin_password:
   c.close(); raise RuntimeError("Set ADMIN_PASSWORD before the first app startup.")
  c.execute("INSERT INTO settings VALUES('admin_hash',?)",(generate_password_hash(admin_password),))
 if not c.execute("SELECT 1 FROM settings WHERE k='duration'").fetchone(): c.execute("INSERT INTO settings VALUES('duration','1800')")
 if not c.execute("SELECT 1 FROM settings WHERE k='theme'").fetchone(): c.execute("INSERT INTO settings VALUES('theme','light')")
 if not c.execute("SELECT COUNT(*) FROM teams").fetchone()[0]:
  codes=[]
  for name,cls in TEAMS:
   code=secrets.token_hex(3).upper(); codes.append(f"{name} ({cls}): {code}")
   c.execute("INSERT INTO teams(name,cls,code_hash) VALUES(?,?,?)",(name,cls,generate_password_hash(code)))
  with open(os.path.join(ROOT,"INITIAL_TEAM_CODES.txt"),"w") as f: f.write("\n".join(codes))
 challenge_count=c.execute("SELECT COUNT(*) FROM challenges").fetchone()[0]
 bank_version=c.execute("SELECT v FROM settings WHERE k='question_bank_version'").fetchone()
 if challenge_count!=TOTAL_QUESTIONS:
  old_by_file={}
  if challenge_count==len(LEGACY_SAMPLES):
   old_questions=c.execute("SELECT * FROM challenges ORDER BY id").fetchall()
   old_by_file={i+1:q for i,q in enumerate(old_questions)}
  elif challenge_count==LEGACY_QUESTION_COUNT:
   old_questions=c.execute("SELECT * FROM challenges ORDER BY id").fetchall()
   old_by_file={q["folder_num"]:q for q in old_questions
                if q["file_num"]==1 and q["question_num"]==1 and q["folder_num"] in range(1,FILE_COUNT+1)}
  c.execute("DELETE FROM attempts")
  c.execute("DELETE FROM challenges")
  c.execute("""UPDATE teams SET started=NULL,completed=NULL,current=1,pending_key=NULL,
    red_flag_count=0,last_red_flag=NULL""")
  question_id=0
  for file_num in range(1,FILE_COUNT+1):
   _,file_category,questions=QUESTION_BANK[file_num-1]
   for question_num in range(1,QUESTIONS_PER_FILE+1):
    question_id+=1
    old=old_by_file.get(file_num) if question_num==1 else None
    title,prompt,answer=questions[question_num-1]
    category=file_category
    if old and not is_previous_sample(old,file_num,question_num):
     title,prompt,answer_hash,category=old["title"],old["prompt"],old["answer_hash"],old["category"]
    else:
     answer_hash=hash_answer(answer)
    c.execute("""INSERT INTO challenges
      (id,title,prompt,answer_hash,category,folder_num,file_num,question_num)
      VALUES(?,?,?,?,?,?,?,?)""",
      (question_id,title,prompt,answer_hash,category,1,file_num,question_num))
  c.execute("INSERT OR REPLACE INTO settings(k,v) VALUES('question_bank_version',?)",(QUESTION_BANK_VERSION,))
 elif bank_version is None:
  for row in c.execute("SELECT * FROM challenges ORDER BY id").fetchall():
   file_num,question_num=row["file_num"],row["question_num"]
   if file_num in range(1,FILE_COUNT+1) and question_num in range(1,QUESTIONS_PER_FILE+1) and is_previous_sample(row,file_num,question_num):
    _,category,questions=QUESTION_BANK[file_num-1]
    title,prompt,answer=questions[question_num-1]
    c.execute("UPDATE challenges SET title=?,prompt=?,answer_hash=?,category=? WHERE id=?",
              (title,prompt,hash_answer(answer),category,row["id"]))
  c.execute("INSERT INTO settings(k,v) VALUES('question_bank_version',?)",(QUESTION_BANK_VERSION,))
 elif bank_version["v"] in ("3","4","5","6","7","8","9") and QUESTION_BANK_VERSION=="10":
  changed_question_ids={"3":tuple(range(1,21))+(27,28),"4":tuple(range(1,17))+(27,28),
                        "5":tuple(range(1,9))+(27,28),"6":(1,27,28),"7":(27,28),
                        "8":(27,28),"9":(27,28)}[bank_version["v"]]
  for question_id in changed_question_ids:
   file_num=(question_id-1)//QUESTIONS_PER_FILE+1
   question_num=(question_id-1)%QUESTIONS_PER_FILE+1
   _,category,questions=QUESTION_BANK[file_num-1]
   title,prompt,answer=questions[question_num-1]
   c.execute("UPDATE challenges SET title=?,prompt=?,answer_hash=?,category=? WHERE id=?",
             (title,prompt,hash_answer(answer),category,question_id))
  c.execute("UPDATE settings SET v=? WHERE k='question_bank_version'",(QUESTION_BANK_VERSION,))
 elif bank_version["v"]!=QUESTION_BANK_VERSION:
  for file_num,(_,category,questions) in enumerate(QUESTION_BANK,1):
   for question_num,(title,prompt,answer) in enumerate(questions,1):
    question_id=(file_num-1)*QUESTIONS_PER_FILE+question_num
    c.execute("UPDATE challenges SET title=?,prompt=?,answer_hash=?,category=? WHERE id=?",
              (title,prompt,hash_answer(answer),category,question_id))
  c.execute("UPDATE settings SET v=? WHERE k='question_bank_version'",(QUESTION_BANK_VERSION,))
 c.execute("""CREATE TABLE IF NOT EXISTS team_question_orders(
   team_id INTEGER NOT NULL,file_num INTEGER NOT NULL,position INTEGER NOT NULL,question_id INTEGER NOT NULL,
   PRIMARY KEY(team_id,file_num,position),UNIQUE(team_id,file_num,question_id))""")
 for team in c.execute("SELECT id FROM teams ORDER BY id").fetchall():
  order=TEAM_QUESTION_ORDERS[(team["id"]-1)%len(TEAM_QUESTION_ORDERS)]
  for file_num in range(1,FILE_COUNT+1):
   for position,question_num in enumerate(order,1):
    question_id=(file_num-1)*QUESTIONS_PER_FILE+question_num
    c.execute("""INSERT OR IGNORE INTO team_question_orders(team_id,file_num,position,question_id)
      VALUES(?,?,?,?)""",(team["id"],file_num,position,question_id))
 c.commit(); c.close()
init()
def get_theme():
 c=conn(); row=c.execute("SELECT v FROM settings WHERE k='theme'").fetchone(); c.close()
 if not row or row["v"] not in ("light","dark"):
  raise RuntimeError("The shared theme setting is missing or invalid.")
 return row["v"]
@app.context_processor
def inject_theme():
 return {"theme":get_theme()}
def norm(s): return " ".join((s or "").strip().lower().split())
def answer_matches(question,answer):
 submitted=norm(answer)
 if check_password_hash(question["answer_hash"],submitted): return True
 return question["title"]=="CPU Arithmetic Unit" and submitted=="alu"
def team_required(fn):
 @wraps(fn)
 def w(*a,**kw):
  if not session.get("team"): return redirect(url_for("team_login"))
  return fn(*a,**kw)
 return w
def admin_required(fn):
 @wraps(fn)
 def w(*a,**kw):
  if not session.get("admin"): return redirect(url_for("admin_login"))
  return fn(*a,**kw)
 return w
def status(t):
 if not t["started"]: return "NOT STARTED",None
 c=conn(); duration=int(c.execute("SELECT v FROM settings WHERE k='duration'").fetchone()["v"]); c.close()
 left=max(0,duration-int(time.time()-t["started"]))
 if t["completed"]: return "COMPLETED",0
 if left<=0: return "TIME UP",0
 return "IN PROGRESS",left
def team_progress(t):
 progress=min(t["current"]-1,TOTAL_QUESTIONS)
 if t["pending_key"]:
  progress=min(progress+1,TOTAL_QUESTIONS)
 return progress
@app.route("/")
def home(): return render_template("home.html")
@app.route("/api/theme")
def theme_status():
 return jsonify(theme=get_theme())
@app.route("/team/login",methods=["GET","POST"])
def team_login():
 c=conn(); teams=c.execute("SELECT id,name,cls FROM teams ORDER BY id").fetchall()
 if request.method=="POST":
  t=c.execute("SELECT * FROM teams WHERE id=?",(request.form.get("team_id"),)).fetchone()
  if t and check_password_hash(t["code_hash"],request.form.get("code","").strip().upper()):
   session.clear(); session["team"]=t["id"]; c.close(); return redirect(url_for("play"))
  flash("Incorrect team or access code.")
 c.close(); return render_template("team_login.html",teams=teams)
@app.route("/play")
@team_required
def play():
 t=get_team(session["team"]); s,left=status(t); c=conn()
 file_num=min((t["current"]-1)//QUESTIONS_PER_FILE+1,FILE_COUNT)
 question_position=(t["current"]-1)%QUESTIONS_PER_FILE+1
 q=None
 if t["current"]<=TOTAL_QUESTIONS and not t["completed"]:
  order=c.execute("""SELECT question_id FROM team_question_orders
    WHERE team_id=? AND file_num=? AND position=?""",(t["id"],file_num,question_position)).fetchone()
  if not order:
   c.close(); return "Question order is unavailable. Contact the administrator.",500
  q=c.execute("SELECT id,title,prompt,category,file_num,question_num FROM challenges WHERE id=?",
              (order["question_id"],)).fetchone()
 c.close(); return render_template("play.html",t=t,s=s,left=left,q=q,total=TOTAL_QUESTIONS,
                                  progress=team_progress(t),file_num=file_num,question_position=question_position,
                                  pending_key=t["pending_key"],file_count=FILE_COUNT,
                                   gate_diagram=({1:"gate-1.svg",2:"gate-2.svg",3:"gate-3.svg",4:"gate-4.svg"}.get(q["question_num"])
                                                 if q and q["file_num"]==2 else None),
                                  monitor_focus=bool(t["started"] and not t["completed"] and s=="IN PROGRESS"))
def get_team(i):
 c=conn(); t=c.execute("SELECT * FROM teams WHERE id=?",(i,)).fetchone(); c.close(); return t
@app.post("/api/start")
@team_required
def start():
 c=conn(); t=c.execute("SELECT * FROM teams WHERE id=?",(session["team"],)).fetchone()
 if not t["started"]: c.execute("UPDATE teams SET started=? WHERE id=?",(time.time(),t["id"])); c.commit()
 c.close(); return jsonify(ok=True)
@app.post("/api/answer")
@team_required
def answer():
 data=request.get_json(silent=True) or {}; c=conn(); c.execute("BEGIN IMMEDIATE")
 t=c.execute("SELECT * FROM teams WHERE id=?",(session["team"],)).fetchone()
 if not t or not t["started"]: c.close(); return jsonify(ok=False,message="Start the round first."),400
 s,left=status(t)
 if s=="TIME UP": c.close(); return jsonify(ok=False,message="Time is up. Answers are locked."),403
 if t["completed"] or t["current"]>TOTAL_QUESTIONS: c.close(); return jsonify(ok=True,completed=True,message="All questions completed.")
 if t["pending_key"]: c.close(); return jsonify(ok=False,message="Enter the file key before answering more questions."),409
 file_num=(t["current"]-1)//QUESTIONS_PER_FILE+1
 question_position=(t["current"]-1)%QUESTIONS_PER_FILE+1
 order=c.execute("""SELECT question_id FROM team_question_orders
   WHERE team_id=? AND file_num=? AND position=?""",(t["id"],file_num,question_position)).fetchone()
 if not order: c.close(); return jsonify(ok=False,message="Question order is unavailable. Contact the administrator."),500
 q=c.execute("SELECT * FROM challenges WHERE id=?",(order["question_id"],)).fetchone()
 if not q: c.close(); return jsonify(ok=False,message="The current question is unavailable. Contact the administrator."),500
 good=answer_matches(q,data.get("answer"))
 c.execute("INSERT INTO attempts(team_id,challenge_id,at,correct) VALUES(?,?,?,?)",(t["id"],q["id"],time.time(),int(good)))
 needs_key=False
 if good:
  if question_position<QUESTIONS_PER_FILE:
   c.execute("UPDATE teams SET current=current+1 WHERE id=?",(t["id"],))
  elif file_num<FILE_COUNT:
   c.execute("UPDATE teams SET pending_key=? WHERE id=?",(secrets.token_hex(3).upper(),t["id"]))
   needs_key=True
  elif t["current"]==TOTAL_QUESTIONS:
   c.execute("UPDATE teams SET current=?,completed=? WHERE id=?",(TOTAL_QUESTIONS+1,time.time(),t["id"]))
  else: c.execute("UPDATE teams SET current=current+1 WHERE id=?",(t["id"],))
 c.commit(); c.close()
 return jsonify(ok=True,correct=good,needs_key=needs_key,
                 completed=good and t["current"]==TOTAL_QUESTIONS,
                 message=("All four answers are correct! Your key for the next file is ready." if needs_key else
                          "Correct! Next question unlocked." if good else "Incorrect. Try again."))
@app.post("/api/unlock")
@team_required
def unlock_file():
 data=request.get_json(silent=True) or {}; c=conn(); c.execute("BEGIN IMMEDIATE")
 t=c.execute("SELECT * FROM teams WHERE id=?",(session["team"],)).fetchone()
 if not t or not t["started"]: c.close(); return jsonify(ok=False,message="Start the round first."),400
 s,left=status(t)
 if s=="TIME UP": c.close(); return jsonify(ok=False,message="Time is up. File access is locked."),403
 if not t["pending_key"]: c.close(); return jsonify(ok=False,message="There is no file key waiting to be entered."),400
 if norm(data.get("key"))!=norm(t["pending_key"]):
  c.close(); return jsonify(ok=False,message="Incorrect file key. Try again."),400
 c.execute("UPDATE teams SET current=current+1,pending_key=NULL WHERE id=?",(t["id"],))
 c.commit(); c.close()
 return jsonify(ok=True,message="File unlocked.")
@app.route("/api/team-status")
@team_required
def team_status():
 t=get_team(session["team"]); s,left=status(t)
 return jsonify(current=min(t["current"],TOTAL_QUESTIONS),progress=team_progress(t),total=TOTAL_QUESTIONS,
                 file_count=FILE_COUNT,completed=bool(t["completed"]),pending_unlock=bool(t["pending_key"]),status=s,left=left)
@app.post("/api/focus-loss")
@team_required
def report_focus_loss():
 c=conn(); c.execute("BEGIN IMMEDIATE")
 t=c.execute("SELECT * FROM teams WHERE id=?",(session["team"],)).fetchone()
 if not t or not t["started"] or t["completed"]:
  c.close(); return jsonify(ok=False,message="No active round to flag."),400
 s,left=status(t)
 if s!="IN PROGRESS":
  c.close(); return jsonify(ok=False,message="The round is no longer active."),403
 c.execute("UPDATE teams SET red_flag_count=red_flag_count+1,last_red_flag=? WHERE id=?",
           (time.time(),t["id"]))
 c.commit(); c.close()
 return jsonify(ok=True)
@app.route("/team/logout")
def team_logout(): session.clear(); return redirect(url_for("home"))
@app.route("/admin/login",methods=["GET","POST"])
def admin_login():
 if request.method=="POST":
  c=conn(); h=c.execute("SELECT v FROM settings WHERE k='admin_hash'").fetchone()["v"]; c.close()
  if check_password_hash(h,request.form.get("password","")): session.clear(); session["admin"]=True; return redirect(url_for("admin"))
  flash("Incorrect administrator password.")
 return render_template("admin_login.html")
@app.route("/admin")
@admin_required
def admin():
 c=conn(); ts=c.execute("SELECT * FROM teams ORDER BY id").fetchall()
 dur=int(c.execute("SELECT v FROM settings WHERE k='duration'").fetchone()["v"])
 qs=c.execute("SELECT id,title,prompt,category,folder_num,file_num,question_num FROM challenges ORDER BY id").fetchall(); c.close()
 questions_by_id={q["id"]:q for q in qs}
 files=[]
 for file_num in range(1,FILE_COUNT+1):
  first_id=(file_num-1)*QUESTIONS_PER_FILE+1
  files.append({"number":file_num,"filename":QUESTION_BANK[file_num-1][0],
                "category":QUESTION_BANK[file_num-1][1],
                "questions":[questions_by_id[first_id+i] for i in range(QUESTIONS_PER_FILE)]})
 rows=[]
 for t in ts:
  s,left=status(t); rows.append(dict(id=t["id"],name=t["name"],cls=t["cls"],progress=team_progress(t),
    red_flag_count=t["red_flag_count"],status=s,left=left,completed=bool(t["completed"]),completed_at=t["completed"]))
 return render_template("admin.html",teams=rows,duration=dur,files=files,total=TOTAL_QUESTIONS,file_count=FILE_COUNT)
@app.post("/admin/theme")
@admin_required
def update_theme():
 data=request.get_json(silent=True) or {}
 theme=data.get("theme")
 if theme not in ("light","dark"):
  return jsonify(ok=False,message="Theme must be light or dark."),400
 c=conn(); c.execute("UPDATE settings SET v=? WHERE k='theme'",(theme,)); c.commit(); c.close()
 return jsonify(ok=True,theme=theme)
@app.route("/api/live")
@admin_required
def live():
 c=conn(); ts=c.execute("SELECT * FROM teams").fetchall()
 last_correct_rows=c.execute("""SELECT team_id,MAX(at) AS last_correct_at FROM attempts
   WHERE correct=1 GROUP BY team_id""").fetchall(); c.close()
 last_correct_at={row["team_id"]:row["last_correct_at"] for row in last_correct_rows}; out=[]
 for t in ts:
  progress=team_progress(t)
  last_correct=last_correct_at.get(t["id"])
  elapsed=max(0,last_correct-t["started"]) if last_correct is not None and t["started"] else None
  s,left=status(t); out.append(dict(name=t["name"],cls=t["cls"],progress=team_progress(t),
   red_flag_count=t["red_flag_count"],last_red_flag=t["last_red_flag"],status=s,left=left,
   completed=bool(t["completed"]),at=t["completed"],team_id=t["id"],
   completed_files=min(progress//QUESTIONS_PER_FILE,FILE_COUNT),
   current_file_progress=0 if progress>=TOTAL_QUESTIONS else progress%QUESTIONS_PER_FILE,
   elapsed_seconds=round(elapsed,3) if elapsed is not None else None,
   qualifier_rank=None))
 out.sort(key=lambda x:(not x["completed"],x["at"] or float("inf"),-x["progress"]))
 qualifiers=sorted((t for t in out if t["progress"]>0 and t["elapsed_seconds"] is not None),
                   key=lambda t:(-t["completed_files"],-t["current_file_progress"],
                                t["elapsed_seconds"],t["team_id"]))[:4]
 for rank,team in enumerate(qualifiers,1): team["qualifier_rank"]=rank
 return jsonify(out)
@app.post("/admin/challenges")
@admin_required
def save_challenges():
 c=conn()
 updates=[]
 for i in range(1,TOTAL_QUESTIONS+1):
  title=request.form.get(f"title{i}","").strip()
  prompt=request.form.get(f"prompt{i}","").strip()
  answer=norm(request.form.get(f"answer{i}"))
  category=request.form.get(f"cat{i}","").strip()
  if not title or not prompt:
   c.close(); flash(f"Question {i} needs both a title and prompt; no changes were saved.")
   return redirect(url_for("admin"))
  updates.append((i,title,prompt,answer,category))
 for i,title,prompt,answer,category in updates:
  if answer:
   c.execute("UPDATE challenges SET title=?,prompt=?,answer_hash=?,category=? WHERE id=?",
             (title,prompt,hash_answer(answer),category,i))
  else:
   c.execute("UPDATE challenges SET title=?,prompt=?,category=? WHERE id=?",
             (title,prompt,category,i))
 c.commit(); c.close(); flash("Challenges and answer keys saved."); return redirect(url_for("admin"))
@app.post("/admin/settings")
@admin_required
def settings():
 try: mins=max(1,min(240,int(request.form.get("minutes","30"))))
 except: mins=30
 c=conn(); c.execute("UPDATE settings SET v=? WHERE k='duration'",(str(mins*60),)); c.commit(); c.close()
 flash("Duration saved for teams that start after the change."); return redirect(url_for("admin"))
@app.post("/admin/reset")
@admin_required
def reset():
 c=conn(); c.execute("""UPDATE teams SET started=NULL,completed=NULL,current=1,pending_key=NULL,
  red_flag_count=0,last_red_flag=NULL"""); c.execute("DELETE FROM attempts"); c.commit(); c.close()
 flash("All team progress reset."); return redirect(url_for("admin"))
@app.route("/admin/codes")
@admin_required
def team_codes():
    path=os.path.join(ROOT,"INITIAL_TEAM_CODES.txt")
    try:
        codes=open(path,encoding="utf-8").read().splitlines()
    except OSError:
        codes=[]
    return render_template("codes.html",codes=codes)

@app.route("/admin/logout")
def admin_logout(): session.clear(); return redirect(url_for("home"))
if __name__=="__main__": app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)),threaded=True)
