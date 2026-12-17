import json

import pytest

from backend.main import GeneDatabase


def test_disconnected_workspace_is_not_recreated_or_overwritten(monkeypatch, tmp_path):
    root = tmp_path / 'EasyLab Next'
    data = root / 'data' / 'breeding'
    data.mkdir(parents=True)
    (root / 'workspace.json').write_text(json.dumps({
        'format': 'easylab.workspace',
        'version': 1,
        'id': 'demo-workspace',
    }))
    (root / '.writer.json').write_text(json.dumps({'token': 'writer-token'}))
    monkeypatch.setenv('EASYLAB_RUNTIME_ROOT', str(root))
    monkeypatch.setenv('EASYLAB_DATA_PATH', str(data))
    monkeypatch.setenv('EASYLAB_WORKSPACE_ID', 'demo-workspace')
    monkeypatch.setenv('EASYLAB_WRITER_ID', 'writer-token')

    database = GeneDatabase()
    database.add_gene_class_pair('cre', 'Cre')
    saved = data / 'gene_database.json'
    previous = saved.read_bytes()

    offline = root.rename(tmp_path / 'offline')
    with pytest.raises(RuntimeError, match='workspace is unavailable'):
        database.add_gene_class_pair('reporter', 'Reporter')
    assert not root.exists()

    offline.rename(root)
    # A different disk can mount at the same path. Even a copied writer
    # file must not allow the old session to write to a different workspace.
    marker = root / 'workspace.json'
    original = marker.read_bytes()
    marker.write_text(json.dumps({**json.loads(original), 'id': 'other-workspace'}))
    with pytest.raises(RuntimeError, match='workspace is unavailable'):
        database.add_gene_class_pair('reporter', 'Reporter')
    assert saved.read_bytes() == previous
    marker.write_bytes(original)

    (root / '.writer.json').write_text(json.dumps({'token': 'different-writer'}))
    with pytest.raises(RuntimeError, match='workspace is unavailable'):
        database.load_database()
    assert saved.read_bytes() == previous
