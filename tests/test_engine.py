"""The real engine and audio-separator's own code around a model that hands back what it is given,
so whatever changes the level on the way is not the model."""

import hashlib
import json

import numpy as np
import onnx
import pytest
import soundfile as sf
from onnx import TensorProto, helper

from sukoon.separation.engine import AudioSeparatorEngine
from sukoon.separation.models import PRIMARY, ModelFile

SR = 44100
SHAPE = [1, 4, 3072, 256]  # what audio-separator feeds an MDX model with the settings below


@pytest.fixture(scope="module")
def pass_through(tmp_path_factory):
    models = tmp_path_factory.mktemp("home") / "models"
    models.mkdir()
    name = PRIMARY["fast"]
    graph = helper.make_graph(
        [helper.make_node("Identity", ["input"], ["output"])],
        "pass-through",
        [helper.make_tensor_value_info("input", TensorProto.FLOAT, SHAPE)],
        [helper.make_tensor_value_info("output", TensorProto.FLOAT, SHAPE)],
    )
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)], ir_version=9)
    onnx.save(model, models / name)
    other_lists = (
        "vr_download_list",
        "mdx_download_vip_list",
        "demucs_download_list",
        "mdx23c_download_list",
        "mdx23c_download_vip_list",
        "roformer_download_list",
    )
    settings = {
        "compensate": 1.0,
        "mdx_dim_f_set": 3072,
        "mdx_dim_t_set": 8,
        "mdx_n_fft_scale_set": 6144,
        "primary_stem": "Vocals",
    }
    found_by = hashlib.md5((models / name).read_bytes(), usedforsecurity=False).hexdigest()
    tables = {
        "download_checks.json": {
            "mdx_download_list": {"Pass through": name},
            **{k: {} for k in other_lists},
        },
        "mdx_model_data.json": {found_by: settings},
        "vr_model_data.json": {},
    }
    for table, content in tables.items():
        (models / table).write_text(json.dumps(content))
    files = tuple(
        ModelFile("fast", p.name, "", p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest())
        for p in models.iterdir()
    )
    engine = AudioSeparatorEngine(models, files)
    engine.prepare("fast", "cpu")
    return engine


@pytest.mark.parametrize("peak", [1.4, 0.5, 0.02])
def test_a_voice_comes_back_at_the_level_it_went_in(pass_through, tmp_path, peak):
    t = np.arange(4 * SR) / SR
    tone = np.sin(2 * np.pi * 440 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.5 * t))
    mixture = (peak * tone / np.abs(tone).max()).astype(np.float32)
    sf.write(tmp_path / "in.wav", np.stack([mixture, mixture], axis=1), SR, subtype="FLOAT")
    pass_through.separate(tmp_path / "in.wav", tmp_path / "out.wav")
    voice, rate = sf.read(tmp_path / "out.wav", dtype="float32")
    assert rate == SR
    # Away from the ends, where the model's windows fade.
    middle = slice(SR, 3 * SR)
    np.testing.assert_allclose(voice[middle, 0], mixture[middle], atol=peak * 0.01)
