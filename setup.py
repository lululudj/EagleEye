from setuptools import setup, find_packages

setup(
    name="eagle-eye",
    version="0.2.0",
    description="鹰眼 - 长文本逻辑架构校验 Agent",
    long_description="对 LLM 生成的长文本进行逻辑架构层面的自动化校验，"
                     "发现突出、异位、跳跃、不合逻辑等结构性问题。",
    packages=find_packages(),
    entry_points={
        "console_scripts": [
            "eagle_eye=eagle_eye.cli:main",
        ],
    },
    python_requires=">=3.10",
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Text Processing :: General",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
    ],
)
