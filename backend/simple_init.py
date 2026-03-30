from app import create_app, db
from app.data.knowledge_seed import DEFAULT_KNOWLEDGE_ARTICLES
from app.models import KnowledgeBase, User

DEFAULT_STUDENT_ID = "test"
DEFAULT_STUDENT_PASSWORD = "test123"


def init_database():
    app = create_app()

    with app.app_context():
        print("正在创建数据库表...")
        db.drop_all()
        db.create_all()

        admin = User(student_id="admin", username="系统管理员", role="admin")
        admin.set_password("admin123")

        test_student = User(
            student_id=DEFAULT_STUDENT_ID,
            username="测试学生",
            emergency_contact="13800138000",
            role="student",
        )
        test_student.set_password(DEFAULT_STUDENT_PASSWORD)

        db.session.add_all([admin, test_student])

        for article_data in DEFAULT_KNOWLEDGE_ARTICLES:
            db.session.add(KnowledgeBase(**article_data))

        try:
            db.session.commit()
            print("数据库初始化成功")
            print("管理员账号: admin / admin123")
            print(f"测试学生账号: {DEFAULT_STUDENT_ID} / {DEFAULT_STUDENT_PASSWORD}")
        except Exception as exc:  # noqa: BLE001
            db.session.rollback()
            print(f"数据库初始化失败: {exc}")


if __name__ == "__main__":
    init_database()
