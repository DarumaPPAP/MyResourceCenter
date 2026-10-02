"""Stable value contract for Website classification v2.

The taxonomy JSON remains the source of truth for names and display metadata;
this set lets validators detect accidental registry additions or omissions.
"""

CATEGORIES = {"Tech", "Idea"}

CANONICAL_TAGS = (
    "Unity", "UnrealEngine", "Godot", "Mobile", "URP", "HDRP", "DirectX", "Vulkan",
    "C#", "C++", "Rendering", "Shader", "ComputeShader", "RenderGraph", "Lighting",
    "Anti-Aliasing", "TAA", "STP", "Upscaling", "PostProcessing", "Transparency",
    "Texture", "Mesh", "Voxel", "Optimization", "Performance", "Memory", "Culling",
    "LOD", "ECS", "AssetManagement", "Load", "Build", "Editor", "Animation", "UI",
    "Camera", "Audio", "AI", "MachineLearning", "LLM", "RAG", "RayTracing", "Particle",
    "AIAgent", "Git", "GitHub", "Physics", "AMD", "NVIDIA",
)
