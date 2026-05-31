import atexit
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger


def send_monday_emails(app):
    from models import db, Word, Subscriber, EmailLog
    from email_service import send_weekly_email

    with app.app_context():
        total_packs = db.session.query(db.func.max(Word.pack_number)).scalar() or 0
        if total_packs == 0:
            print("[SCHEDULER] No word packs loaded — skipping.")
            return 0, 0

        subscribers = Subscriber.query.filter_by(is_active=True).all()
        sent = failed = 0

        for subscriber in subscribers:
            next_pack = (subscriber.packs_sent % total_packs) + 1
            words = (
                Word.query.filter_by(pack_number=next_pack)
                .order_by(Word.position_in_pack)
                .all()
            )
            if not words:
                continue

            success = send_weekly_email(subscriber, [w.to_dict() for w in words], next_pack)

            db.session.add(EmailLog(
                subscriber_id=subscriber.id,
                pack_number=next_pack,
                success=success,
                error_message=None if success else "Send failed",
            ))

            if success:
                subscriber.packs_sent += 1
                sent += 1
            else:
                failed += 1

        db.session.commit()
        print(f"[SCHEDULER] Monday send complete: {sent} sent, {failed} failed")
        return sent, failed


def init_scheduler(app):
    scheduler = BackgroundScheduler()

    scheduler.add_job(
        func=lambda: send_monday_emails(app),
        trigger=CronTrigger(day_of_week='mon', hour=8, minute=0),
        id='monday_vocab_email',
        replace_existing=True,
    )

    scheduler.start()
    atexit.register(scheduler.shutdown)
    return scheduler
