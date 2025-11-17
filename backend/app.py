from flask import Flask, jsonify
from flask_cors import CORS
from sqlalchemy import create_engine, text
from typing import List, Dict


# =========================
# 1. 配置类：DBConfig
# =========================
class DBConfig:
    def __init__(self, user: str, password: str, host: str, port: int, database: str):
        self.user = user
        self.password = password
        self.host = host
        self.port = port
        self.database = database

    @property
    def uri(self) -> str:
        # sqlalchemy+pymysql 连接串
        return f"mysql+pymysql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"


# =========================
# 2. DB 助手类：DBHelper
# =========================
class DBHelper:
    """
    封装数据库连接和执行 SQL 的通用逻辑。
    """

    def __init__(self, config: DBConfig):
        self.engine = create_engine(config.uri, echo=False, future=True)

    def query(self, sql: str, params: Dict = None) -> List[Dict]:
        """
        执行查询 SQL，返回 list[dict]
        """
        if params is None:
            params = {}
        with self.engine.connect() as conn:
            result = conn.execute(text(sql), params)
            rows = result.fetchall()
            columns = result.keys()
            return [dict(zip(columns, row)) for row in rows]


# =========================
# 3. 仓储层：SalesRepository
# =========================
class SalesRepository:
    """
    专门负责操作 sales 表，只做“查什么、怎么查”，不关心业务逻辑。
    """

    def __init__(self, db_helper: DBHelper):
        self.db = db_helper

    def get_sales_by_day(self) -> List[Dict]:
        sql = """
        SELECT date, SUM(amount) AS total
        FROM sales
        GROUP BY date
        ORDER BY date
        """
        return self.db.query(sql)

    def get_sales_by_category(self) -> List[Dict]:
        sql = """
        SELECT category, SUM(amount) AS total
        FROM sales
        GROUP BY category
        """
        return self.db.query(sql)


# =========================
# 4. 业务层：SalesService
# =========================
class SalesService:
    """
    负责把 Repository 拿到的数据，转换成 ECharts 能直接使用的格式。
    """

    def __init__(self, repo: SalesRepository):
        self.repo = repo

    def get_sales_by_day_chart(self) -> Dict:
        """
        返回折线图需要的数据结构：
        {
          "xAxis": [...],
          "series": [...]
        }
        """
        rows = self.repo.get_sales_by_day()
        x_axis = [row["date"].strftime("%Y-%m-%d") for row in rows]
        series = [float(row["total"]) for row in rows]

        return {
            "xAxis": x_axis,
            "series": series
        }

    def get_sales_by_category_chart(self) -> Dict:
        """
        返回饼图需要的数据结构：
        {
          "data": [
            {"name": "...", "value": ...},
            ...
          ]
        }
        """
        rows = self.repo.get_sales_by_category()
        data = [
            {"name": row["category"], "value": float(row["total"])}
            for row in rows
        ]
        return {
            "data": data
        }


# =========================
# 5. 控制器层：SalesController
# =========================
class SalesController:
    """
    控制器：把 HTTP 请求转发给 Service。
    使用类方法作为 view_func，真正做到“面向对象的路由”。
    """

    def __init__(self, app: Flask, service: SalesService):
        self.app = app
        self.service = service
        self._register_routes()

    def _register_routes(self):
        self.app.add_url_rule(
            "/api/sales/by_day",
            view_func=self.sales_by_day,
            methods=["GET"]
        )
        self.app.add_url_rule(
            "/api/sales/by_category",
            view_func=self.sales_by_category,
            methods=["GET"]
        )

    def sales_by_day(self):
        data = self.service.get_sales_by_day_chart()
        return jsonify(data)

    def sales_by_category(self):
        data = self.service.get_sales_by_category_chart()
        return jsonify(data)


# =========================
# 6. 应用封装：Application
# =========================
class Application:
    """
    应用入口，负责组装所有对象并运行 Flask。
    """

    def __init__(self):
        self.app = Flask(__name__)
        CORS(self.app)

        # 1. 创建配置对象（根据本地 MySQL 修改）
        db_config = DBConfig(
            user="root",        
            password="NewStrong_2025#", 
            host="localhost",
            port=3306,
            database="testdb"
        )

        # 2. 依赖注入
        db_helper = DBHelper(db_config)
        sales_repo = SalesRepository(db_helper)
        sales_service = SalesService(sales_repo)
        self.sales_controller = SalesController(self.app, sales_service)

    def run(self):
        self.app.run(debug=True)


if __name__ == "__main__":
    application = Application()
    application.run()
