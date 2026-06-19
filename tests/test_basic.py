"""
基础冒烟测试 — 验证所有核心模块能正常 import 和运行。
无需数据库即可运行。
"""
import sys
sys.path.insert(0, ".")


def test_imports():
    """验证所有关键模块能正常导入。"""
    errors = []

    modules = [
        # Core
        ("app.core.config", "get_settings"),
        ("app.core.security", "hash_password, verify_password, create_access_token, decode_token"),
        # Services
        ("app.services.embedding", "embed_texts, embed_text"),
        ("app.services.spec_service", "SpecService"),
        ("app.services.ai_service", "AIService"),
        ("app.services.drawing_service", "DrawingService"),
        # Models (need Base imported)
    ]

    for mod_path, symbols in modules:
        try:
            mod = __import__(mod_path, fromlist=["dummy"])
            for sym in symbols.split(", "):
                getattr(mod, sym.strip())
            print(f"  ✓ {mod_path}")
        except Exception as e:
            errors.append(f"  ✗ {mod_path}: {e}")
            print(f"  ✗ {mod_path}: {e}")

    return errors


def test_config():
    """验证配置加载。"""
    from app.core.config import get_settings
    settings = get_settings()
    assert settings.app_env == "development"
    assert settings.debug is True
    assert "psycopg" in settings.database_url
    print(f"  ✓ Config loaded (DB: psycopg, embed_dim: {settings.embedding_dim})")


def test_security():
    """验证密码哈希和 JWT 令牌。"""
    from app.core.security import hash_password, verify_password, create_access_token, decode_token

    pw = "test123"
    hashed = hash_password(pw)
    assert verify_password(pw, hashed)
    assert not verify_password("wrong", hashed)
    print("  ✓ Password hashing works")

    token = create_access_token({"sub": "user-1", "role": "engineer"})
    payload = decode_token(token)
    assert payload["sub"] == "user-1"
    assert payload["role"] == "engineer"
    print("  ✓ JWT token creation/decoding works")


def test_drawing_service():
    """验证 ezdxf 出图基本功能。"""
    from app.services.drawing_service import DrawingService
    svc = DrawingService()

    # Test plan view
    dxf_bytes = svc.generate_plan_view(
        project_name="测试项目",
        scale="1:500",
        pipes=[
            {"x1": 0, "y1": 0, "x2": 100, "y2": 0, "diameter": 400, "type": "storm"},
            {"x1": 100, "y1": 0, "x2": 200, "y2": 100, "diameter": 500, "type": "sewage"},
        ],
        manholes=[
            {"x": 0, "y": 0, "diameter": 1000, "label": "W1", "ground_elev": 5.2, "invert_elev": 3.5},
            {"x": 200, "y": 100, "diameter": 1000, "label": "W3", "ground_elev": 4.8, "invert_elev": 3.0},
        ],
    )
    assert dxf_bytes.startswith(b"  0\r\nSECTION") or dxf_bytes.startswith(b"0\nSECTION")
    print(f"  ✓ Plan view DXF generated ({len(dxf_bytes)} bytes)")

    # Test profile view
    dxf_bytes2 = svc.generate_profile_view(
        project_name="纵断面测试",
        pipes=[
            {"chainage": 0, "ground_elev": 10, "invert_elev": 8, "diameter": 500, "slope": 0.003, "length": 100},
            {"chainage": 100, "ground_elev": 9.5, "invert_elev": 7.7, "diameter": 500, "slope": 0.003, "length": 100},
        ],
    )
    print(f"  ✓ Profile view DXF generated ({len(dxf_bytes2)} bytes)")


def test_spec_chunking():
    """验证规范分块逻辑。"""
    from app.services.spec_service import SpecService
    svc = SpecService()

    sample_text = """
4 雨水管渠设计

4.1 一般规定

4.1.1 雨水管渠设计重现期，应根据汇水地区性质、地形特点和气候特征等因素确定。
同一排水系统可采用不同的设计重现期。

4.1.2 雨水管渠的设计流量，应按下式计算：
Q=qψF

4.2 雨水管渠水力计算

4.2.1 雨水管道应按满管流设计。
    """

    chunks = svc._split_by_clause(sample_text)
    assert len(chunks) >= 3, f"Expected >= 3 chunks, got {len(chunks)}"
    print(f"  ✓ Chunked into {len(chunks)} clauses")
    for i, c in enumerate(chunks):
        print(f"    [{i}] {c.get('clause_number', 'N/A')}: {c['content'][:60]}...")


def test_ai_service_structure():
    """验证 AI Service 结构。"""
    from app.services.ai_service import AIService, SYSTEM_PROMPTS, TOOLS
    assert "general" in SYSTEM_PROMPTS
    assert "spec_query" in SYSTEM_PROMPTS
    assert len(TOOLS) == 2
    assert TOOLS[0]["name"] == "search_standards"
    print(f"  ✓ AI Service: {len(SYSTEM_PROMPTS)} system prompts, {len(TOOLS)} tools defined")


if __name__ == "__main__":
    print("=" * 60)
    print("  智能排水设计助手 — 基础冒烟测试")
    print("=" * 60)

    tests = [
        ("Config加载", test_config),
        ("安全模块 (JWT + 密码)", test_security),
        ("模块导入", test_imports),
        ("规范分块 (SpecService)", test_spec_chunking),
        ("AI服务结构", test_ai_service_structure),
        ("CAD出图 (ezdxf)", test_drawing_service),
    ]

    passed = 0
    failed = 0
    for name, fn in tests:
        print(f"\n▶ {name}")
        try:
            fn()
            passed += 1
        except Exception as e:
            failed += 1
            import traceback
            print(f"  ✗ FAILED: {e}")
            traceback.print_exc()

    print(f"\n{'=' * 60}")
    print(f"  结果: {passed} 通过 / {failed} 失败 / {len(tests)} 总计")
    print(f"{'=' * 60}")
