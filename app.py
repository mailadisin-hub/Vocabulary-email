import csv
import io
import os

from dotenv import load_dotenv
from flask import Flask, abort, flash, redirect, render_template, request, url_for

load_dotenv()

from models import EmailLog, Subscriber, Word, db
from scheduler import init_scheduler

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///vocab.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', 'admin123')

db.init_app(app)

with app.app_context():
    db.create_all()

init_scheduler(app)


# ---------------------------------------------------------------------------
# Public routes
# ---------------------------------------------------------------------------

@app.route('/')
def index():
    total_packs = db.session.query(db.func.max(Word.pack_number)).scalar() or 0
    return render_template('index.html', total_packs=total_packs)


@app.route('/subscribe', methods=['POST'])
def subscribe():
    email = request.form.get('email', '').strip().lower()
    name = request.form.get('name', '').strip()

    if not email or '@' not in email:
        flash('Please enter a valid email address.', 'error')
        return redirect(url_for('index'))

    existing = Subscriber.query.filter_by(email=email).first()
    if existing:
        if not existing.is_active:
            existing.is_active = True
            existing.name = name or existing.name
            db.session.commit()
            flash("Welcome back! You've been re-subscribed.", 'success')
        else:
            flash("You're already subscribed!", 'info')
        return redirect(url_for('index'))

    db.session.add(Subscriber(email=email, name=name))
    db.session.commit()
    return render_template('success.html', name=name or 'there', email=email)


@app.route('/unsubscribe/<token>')
def unsubscribe(token):
    subscriber = Subscriber.query.filter_by(unsubscribe_token=token).first_or_404()
    subscriber.is_active = False
    db.session.commit()
    return render_template('unsubscribe.html', name=subscriber.name or subscriber.email)


# ---------------------------------------------------------------------------
# Admin routes  (protected by ?key=ADMIN_PASSWORD)
# ---------------------------------------------------------------------------

def _require_admin():
    key = request.values.get('key', '')
    if key != ADMIN_PASSWORD:
        abort(403)
    return key


@app.route('/admin')
def admin():
    key = request.args.get('key', '')
    if key != ADMIN_PASSWORD:
        return render_template('admin/login.html')

    subscribers = Subscriber.query.order_by(Subscriber.subscribed_at.desc()).all()
    total_words = Word.query.count()
    total_packs = db.session.query(db.func.max(Word.pack_number)).scalar() or 0
    recent_logs = (
        EmailLog.query.order_by(EmailLog.sent_at.desc()).limit(30).all()
    )
    subscriber_map = {s.id: s for s in subscribers}

    return render_template(
        'admin/dashboard.html',
        subscribers=subscribers,
        total_words=total_words,
        total_packs=total_packs,
        recent_logs=recent_logs,
        subscriber_map=subscriber_map,
        key=key,
    )


@app.route('/admin/upload', methods=['POST'])
def upload_words():
    key = _require_admin()

    if 'file' not in request.files or request.files['file'].filename == '':
        flash('No file selected.', 'error')
        return redirect(url_for('admin', key=key))

    file = request.files['file']
    if not file.filename.lower().endswith('.csv'):
        flash('Please upload a CSV file.', 'error')
        return redirect(url_for('admin', key=key))

    replace = request.form.get('replace') == 'true'
    if replace:
        Word.query.delete()
        db.session.commit()
        pack_number, position = 1, 1
    else:
        max_pack = db.session.query(db.func.max(Word.pack_number)).scalar() or 0
        if max_pack == 0:
            pack_number, position = 1, 1
        else:
            max_pos = (
                db.session.query(db.func.max(Word.position_in_pack))
                .filter_by(pack_number=max_pack)
                .scalar() or 0
            )
            if max_pos >= 10:
                pack_number, position = max_pack + 1, 1
            else:
                pack_number, position = max_pack, max_pos + 1

    content = file.read().decode('utf-8-sig')
    reader = csv.DictReader(io.StringIO(content))
    words_added = 0

    for row in reader:
        word_text = (row.get('word') or '').strip()
        if not word_text:
            continue

        db.session.add(Word(
            word=word_text,
            definition=(row.get('definition') or '').strip(),
            example=(row.get('example') or '').strip(),
            synonyms=(row.get('synonyms') or '').strip(),
            antonyms=(row.get('antonyms') or '').strip(),
            pack_number=pack_number,
            position_in_pack=position,
        ))
        words_added += 1
        position += 1
        if position > 10:
            pack_number += 1
            position = 1

    db.session.commit()
    final_packs = pack_number - 1 + (1 if position > 1 else 0)
    flash(f'Imported {words_added} words into {final_packs} weekly packs.', 'success')
    return redirect(url_for('admin', key=key))


@app.route('/admin/send-now', methods=['POST'])
def send_now():
    key = _require_admin()
    from scheduler import send_monday_emails
    sent, failed = send_monday_emails(app)
    flash(f'Done: {sent} emails sent, {failed} failed.', 'success' if failed == 0 else 'warning')
    return redirect(url_for('admin', key=key))


@app.route('/admin/send-test', methods=['POST'])
def send_test():
    key = _require_admin()
    from email_service import send_test_email

    test_email = request.form.get('test_email', '').strip()
    if not test_email:
        flash('Enter a test email address.', 'error')
        return redirect(url_for('admin', key=key))

    pack_number = 1
    words = (
        Word.query.filter_by(pack_number=pack_number)
        .order_by(Word.position_in_pack)
        .all()
    )
    words_data = [w.to_dict() for w in words] if words else _placeholder_words()

    success = send_test_email(test_email, words_data, pack_number)
    if success:
        flash(f'Test email sent to {test_email}!', 'success')
    else:
        flash('Send failed — check GMAIL_USER and GMAIL_APP_PASSWORD in .env', 'error')
    return redirect(url_for('admin', key=key))


@app.route('/preview/pack/<int:pack_number>')
def preview_pack(pack_number):
    words = (
        Word.query.filter_by(pack_number=pack_number)
        .order_by(Word.position_in_pack)
        .all()
    )
    if not words:
        abort(404)
    return render_template(
        'email/weekly_vocab.html',
        words=[w.to_dict() for w in words],
        pack_number=pack_number,
        subscriber_name='Preview',
        unsubscribe_url='#',
    )


def _placeholder_words():
    return [
        {'word': 'Eloquent', 'definition': 'Fluent and persuasive in speech or writing.',
         'example': 'She gave an eloquent speech at the assembly.',
         'synonyms': ['articulate', 'expressive'], 'antonyms': ['inarticulate']},
    ]


if __name__ == '__main__':
    app.run(debug=True)
