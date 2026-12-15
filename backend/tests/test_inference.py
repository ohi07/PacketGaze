import numpy as np
from sklearn.preprocessing import RobustScaler

from backend.app.inference import Engine
from backend.app.schemas import Flow
from ml.export_onnx import export
from ml.train import features, split


def test_parity():
    export()


def test_scale_and_rank():
    train, val, test = split()
    assert set(train.label) == {"normal"}
    assert not set(train.index) & (set(test.index) | set(val.index))
    engine = Engine()
    flow = Flow(**test.iloc[0].to_dict())
    x = engine.normalize([flow])
    np.testing.assert_allclose(
        x, RobustScaler().fit(train[features]).transform(test[features][:1]), rtol=1e-6
    )
    e = (x - engine.session.run(None, {"x": x})[0])[0] ** 2
    event = engine.score([flow])[0][0]
    assert event.score == e.mean()
    assert list(event.top) == [features[i] for i in e.argsort()[:-4:-1]]
