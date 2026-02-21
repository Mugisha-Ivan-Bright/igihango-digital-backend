"""
Seed script — run AFTER Docker is up:
  docker exec igihango_api python -m app.seed
"""
from datetime import datetime, timedelta
from .database import SessionLocal, engine
from . import models

# Simple password hashing for seeding (avoid bcrypt issues)
import hashlib

def hash_password(password: str) -> str:
    """Simple hash for seeding - in production use proper bcrypt"""
    return hashlib.sha256(password.encode()).hexdigest()

def seed():
    # Auto-create tables
    models.Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # Skip if already seeded
    if db.query(models.User).count() > 0:
        print("Database already seeded.")
        db.close()
        return

    print("Seeding database with Rwanda data...")

    # ─── Sectors ───────────────────────────────────────────────────────────────
    sector_data = [
        {"name": "Gasabo", "district": "Kigali", "province": "Kigali City", "population": 534000, "area_km2": 167},
        {"name": "Kicukiro", "district": "Kigali", "province": "Kigali City", "population": 320000, "area_km2": 101},
        {"name": "Nyarugenge", "district": "Kigali", "province": "Kigali City", "population": 273000, "area_km2": 67},
        {"name": "Musanze", "district": "Musanze", "province": "Northern Province", "population": 367000, "area_km2": 592},
        {"name": "Nyagatare", "district": "Nyagatare", "province": "Eastern Province", "population": 486000, "area_km2": 1729},
        {"name": "Rubavu", "district": "Rubavu", "province": "Western Province", "population": 403000, "area_km2": 519},
    ]

    sectors = []
    for s in sector_data:
        sector = models.Sector(**s)
        db.add(sector)
        sectors.append(sector)
    db.flush()

    # ─── Mayor ─────────────────────────────────────────────────────────────────
    mayor = models.User(
        national_id="1199800000001",
        full_name="Dr. Jean-Pierre Habimana",
        role=models.UserRole.MAYOR,
        sector_id=None,
        password_hash=hash_password("Mayor@2026"),
        phone="+250788000001",
        avatar_url=None,
    )
    db.add(mayor)
    db.flush()

    # ─── Executive Secretaries ─────────────────────────────────────────────────
    exec_secs_data = [
        {"national_id": "1199800000002", "full_name": "Alice Mutoni",      "sector": "Gasabo",     "phone": "+250788000002"},
        {"national_id": "1199800000003", "full_name": "Robert Habimana",   "sector": "Kicukiro",   "phone": "+250788000003"},
        {"national_id": "1199800000004", "full_name": "Diane Uwimana",     "sector": "Nyarugenge", "phone": "+250788000004"},
        {"national_id": "1199800000005", "full_name": "Pascal Nkurunziza", "sector": "Musanze",    "phone": "+250788000005"},
        {"national_id": "1199800000006", "full_name": "Sophie Umutoni",    "sector": "Nyagatare",  "phone": "+250788000006"},
        {"national_id": "1199800000007", "full_name": "Felix Nshimiyimana","sector": "Rubavu",     "phone": "+250788000007"},
    ]

    sector_map = {s.name: s for s in sectors}
    exec_secs = []
    for es in exec_secs_data:
        sector = sector_map[es["sector"]]
        user = models.User(
            national_id=es["national_id"],
            full_name=es["full_name"],
            role=models.UserRole.EXEC_SEC,
            sector_id=sector.id,
            password_hash=hash_password("Sector@2026"),
            phone=es["phone"],
        )
        db.add(user)
        exec_secs.append((user, sector))
    db.flush()

    # ─── Imihigo targets ───────────────────────────────────────────────────────
    now = datetime.utcnow()
    q1_deadline = datetime(2026, 3, 31)
    q2_deadline = datetime(2026, 6, 30)

    imihigo_data = [
        # Gasabo
        {"sector": "Gasabo", "title": "Kubaka Kwa Amazu Yo Kwita Ku Bazima 3", "category": models.ImihigoCategory.HEALTH,          "target": 3,    "current": 2.7,  "unit": "amazu",    "deadline": q1_deadline, "status": models.ImihigoStatus.ON_TRACK},
        {"sector": "Gasabo", "title": "Gusana Inzira Iherereye mu Mugi (km)",  "category": models.ImihigoCategory.INFRASTRUCTURE,   "target": 12,   "current": 10.1, "unit": "km",       "deadline": q1_deadline, "status": models.ImihigoStatus.ON_TRACK},
        {"sector": "Gasabo", "title": "Gukora Imyitozo y'Ubuhinzi (ibikorwa)", "category": models.ImihigoCategory.AGRICULTURE,      "target": 500,  "current": 320,  "unit": "abantu",   "deadline": q2_deadline, "status": models.ImihigoStatus.ON_TRACK},
        # Kicukiro
        {"sector": "Kicukiro", "title": "Kuzimba Amashuri Abanza 2",           "category": models.ImihigoCategory.EDUCATION,        "target": 2,    "current": 1.0,  "unit": "amashuri", "deadline": q1_deadline, "status": models.ImihigoStatus.ON_TRACK},
        {"sector": "Kicukiro", "title": "Guha Ubuzima Bw'Intege 60%",          "category": models.ImihigoCategory.HEALTH,           "target": 100,  "current": 61,   "unit": "%",        "deadline": q1_deadline, "status": models.ImihigoStatus.ON_TRACK},
        # Nyarugenge
        {"sector": "Nyarugenge", "title": "Gusasira Inzira Nyamukuru (km)",    "category": models.ImihigoCategory.INFRASTRUCTURE,   "target": 8,    "current": 6.2,  "unit": "km",       "deadline": q1_deadline, "status": models.ImihigoStatus.ON_TRACK},
        {"sector": "Nyarugenge", "title": "Kugabanya Ubucuruzi Bw'Amacakara",  "category": models.ImihigoCategory.SOCIAL,           "target": 100,  "current": 77,   "unit": "%",        "deadline": q2_deadline, "status": models.ImihigoStatus.ON_TRACK},
        # Musanze
        {"sector": "Musanze", "title": "Gutanga Uburenganzira kuri Inyandiko",  "category": models.ImihigoCategory.SOCIAL,           "target": 1000, "current": 450,  "unit": "inyandiko","deadline": q1_deadline, "status": models.ImihigoStatus.RED_FLAG},
        {"sector": "Musanze", "title": "Gusana Umuyoboro w'Amazi (km)",        "category": models.ImihigoCategory.ENVIRONMENT,      "target": 15,   "current": 6.0,  "unit": "km",       "deadline": q1_deadline, "status": models.ImihigoStatus.DELAYED},
        # Nyagatare
        {"sector": "Nyagatare", "title": "Guteza Imbere Ubuhinzi bw'Inka (%)","category": models.ImihigoCategory.AGRICULTURE,      "target": 100,  "current": 82,   "unit": "%",        "deadline": q1_deadline, "status": models.ImihigoStatus.ON_TRACK},
        {"sector": "Nyagatare", "title": "Kubaka Akazu k'Imiturire 50",       "category": models.ImihigoCategory.INFRASTRUCTURE,   "target": 50,   "current": 41,   "unit": "amazu",    "deadline": q2_deadline, "status": models.ImihigoStatus.ON_TRACK},
        # Rubavu
        {"sector": "Rubavu", "title": "Gusana Indege y'Amazi (km)",            "category": models.ImihigoCategory.ENVIRONMENT,      "target": 20,   "current": 13,   "unit": "km",       "deadline": q1_deadline, "status": models.ImihigoStatus.ON_TRACK},
        {"sector": "Rubavu", "title": "Kwigisha Ubuhinzi bw'Isoko (abantu)",   "category": models.ImihigoCategory.AGRICULTURE,      "target": 300,  "current": 195,  "unit": "abantu",   "deadline": q2_deadline, "status": models.ImihigoStatus.ON_TRACK},
    ]

    imihigo_map = {}
    for im in imihigo_data:
        sector = sector_map[im["sector"]]
        obj = models.Imihigo(
            sector_id=sector.id,
            title=im["title"],
            category=im["category"],
            target_value=im["target"],
            current_value=im["current"],
            unit=im["unit"],
            deadline=im["deadline"],
            status=im["status"],
        )
        db.add(obj)
        db.flush()
        imihigo_map.setdefault(im["sector"], []).append(obj)

    # ─── Tasks ─────────────────────────────────────────────────────────────────
    task_data = [
        # Gasabo - Health clinic
        {"sector": "Gasabo", "imihigo_idx": 0, "title": "Kwugurura Inzu Nshya ya Gasabo Health Centre", "priority": models.TaskPriority.HIGH,   "status": models.TaskStatus.VERIFIED,     "due": now - timedelta(days=10)},
        {"sector": "Gasabo", "imihigo_idx": 0, "title": "Gutanga Ibikoresho by'Ubuvuzi",               "priority": models.TaskPriority.HIGH,   "status": models.TaskStatus.IN_PROGRESS,  "due": now + timedelta(days=15)},
        # Gasabo - Roads
        {"sector": "Gasabo", "imihigo_idx": 1, "title": "Gukora Inzira Remera - Kimisagara (4km)",    "priority": models.TaskPriority.HIGH,   "status": models.TaskStatus.COMPLETED,    "due": now - timedelta(days=5)},
        {"sector": "Gasabo", "imihigo_idx": 1, "title": "Kubaka Inzira Kacyiru - Gisozi (3km)",       "priority": models.TaskPriority.MEDIUM, "status": models.TaskStatus.IN_PROGRESS,  "due": now + timedelta(days=20)},
        # Kicukiro - Schools
        {"sector": "Kicukiro", "imihigo_idx": 0, "title": "Kubaka Ishuri Ry'Ibanze rya Niboye",      "priority": models.TaskPriority.HIGH,   "status": models.TaskStatus.IN_PROGRESS,  "due": now + timedelta(days=30)},
        {"sector": "Kicukiro", "imihigo_idx": 0, "title": "Kugura Inyubako y'Ishuri Rya Gahanga",    "priority": models.TaskPriority.MEDIUM, "status": models.TaskStatus.PENDING,      "due": now + timedelta(days=60)},
        # Musanze - Land Titles (Red Flag)
        {"sector": "Musanze", "imihigo_idx": 0, "title": "Gutanga Impapuro z'Ubutaka (500 mbere)",   "priority": models.TaskPriority.HIGH,   "status": models.TaskStatus.PENDING,      "due": now + timedelta(days=5)},
        {"sector": "Musanze", "imihigo_idx": 0, "title": "Kwegeranya Dossier za Nyabihu",            "priority": models.TaskPriority.HIGH,   "status": models.TaskStatus.IN_PROGRESS,  "due": now + timedelta(days=10)},
        # Nyagatare - Agriculture
        {"sector": "Nyagatare", "imihigo_idx": 0, "title": "Guteza Imbere Ubuhinzi bw'Inka kuri Site A","priority": models.TaskPriority.MEDIUM, "status": models.TaskStatus.COMPLETED,  "due": now - timedelta(days=20)},
        {"sector": "Nyagatare", "imihigo_idx": 0, "title": "Kwegeranya Abantu 200 ba Cooperative",   "priority": models.TaskPriority.MEDIUM, "status": models.TaskStatus.VERIFIED,     "due": now - timedelta(days=8)},
        # Rubavu - Environment
        {"sector": "Rubavu", "imihigo_idx": 0, "title": "Gusana Umuyoboro w'Amazi (5km mbere)",      "priority": models.TaskPriority.HIGH,   "status": models.TaskStatus.IN_PROGRESS,  "due": now + timedelta(days=12)},
        {"sector": "Rubavu", "imihigo_idx": 0, "title": "Gupanga Imitungo y'Ibidukikije",            "priority": models.TaskPriority.LOW,    "status": models.TaskStatus.PENDING,      "due": now + timedelta(days=45)},
    ]

    task_objs = []
    sector_exec = {name: user for user, sector in exec_secs for name in [sector.name]}
    for td in task_data:
        sector = sector_map[td["sector"]]
        im_list = imihigo_map.get(td["sector"], [])
        im = im_list[td["imihigo_idx"]] if im_list else None
        exec_user = sector_exec.get(td["sector"])
        task = models.Task(
            imihigo_id=im.id if im else None,
            sector_id=sector.id,
            title=td["title"],
            assigned_to=exec_user.id if exec_user else None,
            priority=td["priority"],
            status=td["status"],
            due_date=td["due"],
        )
        db.add(task)
        task_objs.append(task)
    db.flush()

    # ─── Notifications ─────────────────────────────────────────────────────────
    notif_data = [
        (mayor.id, "Musanze Red Flag Alert", "Land title processing is critically delayed — 550 pending.", "WARNING"),
        (mayor.id, "Gasabo Report Approved", "Health centre construction phase 1 verified successfully.", "SUCCESS"),
        (mayor.id, "Q1 Target Review", "Q1 Imihigo review meeting scheduled for March 31.", "INFO"),
    ]
    for (user_id_n, title, body, ntype) in notif_data:
        db.add(models.Notification(user_id=user_id_n, title=title, body=body, notif_type=ntype))

    # One notification per exec sec
    for user, sector in exec_secs:
        db.add(models.Notification(
            user_id=user.id,
            title="Ibyo Gutegurwa kuri Q1",
            body=f"Imihigo ya {sector.name} itegerejwe kugerwaho mbere ya Werurwe 31.",
            notif_type="INFO",
        ))

    # ─── Sample messages ───────────────────────────────────────────────────────
    gasabo_exec = sector_exec.get("Gasabo")
    musanze_exec = sector_exec.get("Musanze")
    if gasabo_exec:
        db.add(models.Message(sender_id=mayor.id, receiver_id=gasabo_exec.id, content="Muraho Alice, ko imihigo ya Gasabo izagera neza?", message_type=models.MessageType.TEXT))
        db.add(models.Message(sender_id=gasabo_exec.id, receiver_id=mayor.id, content="Yego Bwana Burugumestri, tuzabona ibisubizo by'igihe.", message_type=models.MessageType.TEXT))
    if musanze_exec:
        db.add(models.Message(sender_id=mayor.id, receiver_id=musanze_exec.id, content="Pascal, turaburana inshingano za Land Titles. Ndashaka raporo kuri uyu wa 5.", message_type=models.MessageType.TEXT))
        db.add(models.Message(sender_id=musanze_exec.id, receiver_id=mayor.id, content="Yego Bwana Burugumestri, raporo izaba iteguwe.", message_type=models.MessageType.TEXT))

    db.commit()
    db.close()

    print("\n✅ Database seeded successfully!")
    print("\n=== LOGIN CREDENTIALS ===")
    print(f"{'Role':<20} {'National ID':<20} {'Password':<20} {'Sector'}")
    print("-" * 70)
    print(f"{'MAYOR':<20} {'1199800000001':<20} {'Mayor@2026':<20} All Sectors")
    for es_info in exec_secs_data:
        print(f"{'EXEC_SEC':<20} {es_info['national_id']:<20} {'Sector@2026':<20} {es_info['sector']}")


if __name__ == "__main__":
    seed()
