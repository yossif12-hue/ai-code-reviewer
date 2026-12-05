from app.analyzer.engine import analyze_code


def test_javascript_security_and_debug_rules():
    result = analyze_code('const token = "secret";\nconsole.log(token);\nconst sql = "SELECT * FROM users WHERE id = " + userId;\nconst value = eval(input);', 'service.js', 'javascript')
    rules = {item['rule_id'] for item in result['findings']}
    assert {'GEN004', 'GEN005', 'GEN006', 'GEN007'}.issubset(rules)
    assert result['language'] == 'javascript'


def test_go_comments_are_analyzed():
    result = analyze_code('// TODO: document this handler\nfunc main() {}', 'main.go', 'go')
    assert result['comment_insights']['todos'] == 1
    assert result['comment_insights']['comments'] == 1


def test_sql_parameterization_warning():
    result = analyze_code('SELECT * FROM users WHERE id = ' + '" + user_id;', 'query.sql', 'sql')
    assert any(item['rule_id'] == 'GEN007' for item in result['findings'])


def test_python_sql_parameterization_warning():
    result = analyze_code('cursor.execute("SELECT * FROM users WHERE id = " + user_id)', 'query.py', 'python')
    assert any(item['rule_id'] == 'SEC005' for item in result['findings'])
