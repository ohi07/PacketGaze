from sklearn.ensemble import IsolationForest
from torch import nn

from .sample import cfg, features


def baseline():
    return IsolationForest(random_state=cfg["seed"], n_estimators=150)


class Block(nn.Module):
    def __init__(self, w):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(w, w), nn.ReLU(), nn.Linear(w, w))

    def forward(self, x):
        return x + self.net(x)


class ResidualAutoencoder(nn.Sequential):
    def __init__(self, residual=True, inputs=None):
        w, z, f = cfg["width"], cfg["latent"], inputs or len(features)

        def block():
            return Block(w) if residual else nn.Identity()

        super().__init__(
            nn.Linear(f, w),
            nn.ReLU(),
            block(),
            block(),
            nn.Linear(w, z),
            nn.Linear(z, w),
            nn.ReLU(),
            block(),
            block(),
            nn.Linear(w, f),
        )
