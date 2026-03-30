from datetime import timedelta

from app import create_app, db
from app.data.knowledge_seed import seed_knowledge_articles
from app.models import Dialog, EmergencyRecord, KnowledgeBase, User
from app.utils.text_codec import repair_mojibake_text


LEGACY_STUDENT_ID = "20210001"
DEFAULT_STUDENT_ID = "test"
DEFAULT_STUDENT_PASSWORD = "test123"


def _remove_legacy_student():
    legacy = User.query.filter_by(student_id=LEGACY_STUDENT_ID).first()
    if legacy is None:
        return False

    Dialog.query.filter_by(user_id=legacy.id).delete(synchronize_session=False)
    EmergencyRecord.query.filter_by(user_id=legacy.id).delete(synchronize_session=False)
    db.session.delete(legacy)
    return True


def _repair_text_encoding():
    changed = False

    for dialog in Dialog.query.all():
        fixed_content = repair_mojibake_text(dialog.content)
        if fixed_content != dialog.content:
            dialog.content = fixed_content
            changed = True

    for kb in KnowledgeBase.query.all():
        fixed_title = repair_mojibake_text(kb.title)
        fixed_content = repair_mojibake_text(kb.content)
        fixed_category = repair_mojibake_text(kb.category)
        fixed_author = repair_mojibake_text(kb.author)

        if fixed_title != kb.title:
            kb.title = fixed_title
            changed = True
        if fixed_content != kb.content:
            kb.content = fixed_content
            changed = True
        if fixed_category != kb.category:
            kb.category = fixed_category
            changed = True
        if fixed_author != kb.author:
            kb.author = fixed_author
            changed = True

    for user in User.query.all():
        fixed_username = repair_mojibake_text(user.username)
        fixed_contact = repair_mojibake_text(user.emergency_contact)
        if fixed_username != user.username:
            user.username = fixed_username
            changed = True
        if fixed_contact != user.emergency_contact:
            user.emergency_contact = fixed_contact
            changed = True

    return changed


def _ensure_dialog_conversation_ids():
    changed = False

    for user in User.query.all():
        dialogs = (
            Dialog.query.filter_by(user_id=user.id)
            .order_by(Dialog.created_at.asc(), Dialog.id.asc())
            .all()
        )

        current_sid = None
        session_index = 1
        last_at = None

        for dialog in dialogs:
            if dialog.conversation_id:
                current_sid = dialog.conversation_id
                last_at = dialog.created_at
                continue

            should_new_session = (
                current_sid is None
                or last_at is None
                or (
                    dialog.created_at
                    and last_at
                    and dialog.created_at - last_at > timedelta(minutes=45)
                    and dialog.role == "user"
                )
            )

            if should_new_session:
                ts = dialog.created_at.strftime("%Y%m%d%H%M%S") if dialog.created_at else f"idx{session_index}"
                current_sid = f"legacy-{user.id}-{ts}-{session_index}"
                session_index += 1

            dialog.conversation_id = current_sid
            last_at = dialog.created_at
            changed = True

    return changed


def bootstrap_database():
    """Create missing tables and seed minimal default data without dropping data."""
    app = create_app()

    with app.app_context():
        db.create_all()

        changed = False

        if _remove_legacy_student():
            changed = True

        if _repair_text_encoding():
            changed = True

        if _ensure_dialog_conversation_ids():
            changed = True

        admin = User.query.filter_by(student_id="admin").first()
        if admin is None:
            admin = User(student_id="admin", username="系统管理员", role="admin")
            admin.set_password("admin123")
            db.session.add(admin)
            changed = True

        test_student = User.query.filter_by(student_id=DEFAULT_STUDENT_ID).first()
        if test_student is None:
            test_student = User(
                student_id=DEFAULT_STUDENT_ID,
                username="测试学生",
                emergency_contact="13800138000",
                role="student",
            )
            db.session.add(test_student)
            changed = True

        test_student.username = test_student.username or "测试学生"
        test_student.emergency_contact = test_student.emergency_contact or "13800138000"
        test_student.role = "student"
        test_student.set_password(DEFAULT_STUDENT_PASSWORD)
        changed = True

        created_kb, updated_kb = seed_knowledge_articles(
            db.session,
            KnowledgeBase,
            overwrite_existing=False,
        )
        if created_kb or updated_kb:
            changed = True

        if changed:
            db.session.commit()
            print("数据库引导完成：已补齐表结构/默认数据。")
        else:
            print("数据库已就绪：无需初始化。")

        print(f"知识库条目数: {KnowledgeBase.query.count()}（本次新增 {created_kb} 条）")

        print("管理员账号: admin / admin123")
        print(f"测试学生账号: {DEFAULT_STUDENT_ID} / {DEFAULT_STUDENT_PASSWORD}")


if __name__ == "__main__":
    bootstrap_database()
