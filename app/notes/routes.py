import json
from flask import render_template, redirect, url_for, flash, request, make_response
from flask_login import login_required, current_user
from sqlalchemy import select, or_, desc
from ..extensions import db
from ..models import Note, Tag
from . import notes_bp

COLORS = {"violet", "blue", "green", "amber", "rose"}

def owned_note(note_id):
    return db.session.scalar(select(Note).where(
        Note.id == note_id, Note.owner_id == current_user.id
    ))

def parse_tags(raw):
    names = []
    for item in raw.split(","):
        name = item.strip().lower()[:30]
        if name and name not in names:
            names.append(name)
    return names[:8]

def sync_tags(note, raw):
    tags = []
    for name in parse_tags(raw):
        tag = db.session.scalar(select(Tag).where(
            Tag.owner_id == current_user.id, Tag.name == name
        ))
        if not tag:
            tag = Tag(owner_id=current_user.id, name=name)
            db.session.add(tag)
        tags.append(tag)
    note.tags = tags

@notes_bp.get("/")
@login_required
def index():
    query = request.args.get("q", "").strip()[:100]
    view = request.args.get("view", "active")
    tag_filter = request.args.get("tag", "").strip()[:30]
    stmt = select(Note).where(Note.owner_id == current_user.id)
    if view == "archive":
        stmt = stmt.where(Note.is_archived.is_(True))
    else:
        stmt = stmt.where(Note.is_archived.is_(False))
    if query:
        pattern = f"%{query}%"
        stmt = stmt.where(or_(Note.title.ilike(pattern), Note.content.ilike(pattern)))
    if tag_filter:
        stmt = stmt.join(Note.tags).where(Tag.owner_id == current_user.id, Tag.name == tag_filter)
    stmt = stmt.order_by(desc(Note.is_pinned), desc(Note.updated_at))
    page = max(1, request.args.get("page", 1, type=int))
    pagination = db.paginate(stmt, page=page, per_page=9, error_out=False)
    tags = db.session.scalars(select(Tag).where(Tag.owner_id == current_user.id).order_by(Tag.name)).all()
    total = db.session.scalar(select(db.func.count(Note.id)).where(
        Note.owner_id == current_user.id, Note.is_archived.is_(False)
    )) or 0
    archived = db.session.scalar(select(db.func.count(Note.id)).where(
        Note.owner_id == current_user.id, Note.is_archived.is_(True)
    )) or 0
    return render_template("notes/index.html", pagination=pagination, notes=pagination.items,
                           tags=tags, query=query, view=view, tag_filter=tag_filter,
                           total=total, archived=archived)

@notes_bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        color = request.form.get("color", "violet")
        if not title or len(title) > 140:
            flash("A title is required (maximum 140 characters).", "error")
        elif len(content) > 20000:
            flash("Note content must be 20,000 characters or fewer.", "error")
        else:
            note = Note(owner_id=current_user.id, title=title, content=content,
                        color=color if color in COLORS else "violet",
                        is_pinned=request.form.get("is_pinned") == "on")
            db.session.add(note)
            sync_tags(note, request.form.get("tags", ""))
            db.session.commit()
            flash("Note created.", "success")
            return redirect(url_for("notes.index"))
    return render_template("notes/editor.html", note=None)

@notes_bp.route("/<int:note_id>/edit", methods=["GET", "POST"])
@login_required
def edit(note_id):
    note = owned_note(note_id)
    if not note:
        flash("That note could not be found.", "error")
        return redirect(url_for("notes.index"))
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        color = request.form.get("color", "violet")
        if not title or len(title) > 140:
            flash("A title is required (maximum 140 characters).", "error")
        elif len(content) > 20000:
            flash("Note content must be 20,000 characters or fewer.", "error")
        else:
            note.title, note.content = title, content
            note.color = color if color in COLORS else "violet"
            note.is_pinned = request.form.get("is_pinned") == "on"
            sync_tags(note, request.form.get("tags", ""))
            db.session.commit()
            flash("Changes saved.", "success")
            return redirect(url_for("notes.index", view="archive" if note.is_archived else "active"))
    return render_template("notes/editor.html", note=note)

@notes_bp.post("/<int:note_id>/delete")
@login_required
def delete(note_id):
    note = owned_note(note_id)
    if note:
        db.session.delete(note)
        db.session.commit()
        flash("Note permanently deleted.", "info")
    return redirect(url_for("notes.index"))

@notes_bp.post("/<int:note_id>/archive")
@login_required
def archive(note_id):
    note = owned_note(note_id)
    if note:
        note.is_archived = not note.is_archived
        db.session.commit()
        flash("Note moved to " + ("archive." if note.is_archived else "active notes."), "success")
    return redirect(url_for("notes.index", view="archive" if request.args.get("view") == "archive" else "active"))

@notes_bp.post("/<int:note_id>/pin")
@login_required
def pin(note_id):
    note = owned_note(note_id)
    if note:
        note.is_pinned = not note.is_pinned
        db.session.commit()
    return redirect(url_for("notes.index", view=request.args.get("view", "active")))

@notes_bp.get("/export")
@login_required
def export_notes():
    notes = db.session.scalars(select(Note).where(Note.owner_id == current_user.id).order_by(Note.updated_at.desc())).all()
    payload = {
        "format": "quicknotes-export-v1",
        "exported_by": current_user.email,
        "notes": [{
            "title": n.title, "content": n.content, "color": n.color,
            "is_pinned": n.is_pinned, "is_archived": n.is_archived,
            "tags": [t.name for t in n.tags],
            "created_at": n.created_at.isoformat(), "updated_at": n.updated_at.isoformat()
        } for n in notes]
    }
    response = make_response(json.dumps(payload, ensure_ascii=False, indent=2))
    response.headers["Content-Type"] = "application/json; charset=utf-8"
    response.headers["Content-Disposition"] = "attachment; filename=quicknotes-backup.json"
    return response

@notes_bp.route("/import", methods=["GET", "POST"])
@login_required
def import_notes():
    if request.method == "POST":
        upload = request.files.get("backup")
        if not upload or not upload.filename.lower().endswith(".json"):
            flash("Choose a Quick Notes JSON backup file.", "error")
        else:
            try:
                data = json.loads(upload.read(2 * 1024 * 1024 + 1))
                if data.get("format") != "quicknotes-export-v1" or not isinstance(data.get("notes"), list):
                    raise ValueError("Unsupported backup format.")
                if len(data["notes"]) > 500:
                    raise ValueError("A backup can contain at most 500 notes.")
                created = 0
                for item in data["notes"]:
                    title = str(item.get("title", "")).strip()[:140]
                    content = str(item.get("content", ""))[:20000]
                    if not title:
                        continue
                    color = item.get("color", "violet")
                    note = Note(owner_id=current_user.id, title=title, content=content,
                                color=color if color in COLORS else "violet",
                                is_pinned=bool(item.get("is_pinned")),
                                is_archived=bool(item.get("is_archived")))
                    db.session.add(note)
                    sync_tags(note, ",".join(item.get("tags", [])))
                    created += 1
                db.session.commit()
                flash(f"Imported {created} notes.", "success")
                return redirect(url_for("notes.index"))
            except (ValueError, TypeError, json.JSONDecodeError):
                db.session.rollback()
                flash("This file is not a valid Quick Notes backup.", "error")
    return render_template("notes/import.html")
