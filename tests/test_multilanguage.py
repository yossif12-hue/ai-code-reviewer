from app.analyzer.engine import analyze_code


def test_javascript_security_and_debug_rules():
    result = analyze_code('const token = "secret";\nconsole.log(token);\nconst value = eval(input);', 'service.js', 'javascript')
    rules = {item['rule_id'] for item in result['findings']}
    assert {'GEN004', 'GEN005', 'GEN006'}.issubset(rules)
    assert result['language'] == 'javascript'


def test_go_comments_are_analyzed():
    result = analyze_code('// TODO: document this handler\nfunc main() {}', 'main.go', 'go')
    assert result['comment_insights']['todos'] == 1
    assert result['comment_insights']['comments'] == 1


def test_sql_parameterization_warning():
    result = analyze_code('SELECT * FROM users WHERE id = ' + '" + user_id;', 'query.sql', 'sql')
    assert any(item['rule_id'] == 'GEN007' for item in result['findings'])
