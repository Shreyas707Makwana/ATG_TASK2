from __future__ import annotations

from typing import Any, Dict, List, Type

from manim import config, tempconfig
from ..base_scene import BaseEduScene


def build_scenes_from_blueprint(blueprint: Dict[str, Any]) -> List[Type[BaseEduScene]]:
    classes: List[Type[BaseEduScene]] = []
    scenes = blueprint.get("scenes", [])

    for scene_spec in scenes:
        name = f"AutoScene_{scene_spec.get('scene_id', len(classes)+1)}"

        def construct(self, _spec=scene_spec):
            self.construct_from_spec(_spec)

        cls = type(name, (BaseEduScene,), {"construct": construct})
        classes.append(cls)

    return classes


__all__ = ["build_scenes_from_blueprint"]
