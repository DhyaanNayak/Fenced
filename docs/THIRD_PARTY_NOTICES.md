# Third-party materials

The [Fenced MIT license](../LICENSE) covers original Fenced code and original research data. Upstream software, models and benchmark materials retain their own terms. The repository includes study outputs and simulator fixtures. See the [data guide](../data/README.md) for provenance.

## Inference dependencies

[Qwen3-4B Q4_K_M](https://huggingface.co/Qwen/Qwen3-4B-GGUF) provided the model. [llama.cpp](https://github.com/ggml-org/llama.cpp) build b13534 served it locally. The optional [Windows setup script](../scripts/setup.ps1) downloads the weights, runtime and CUDA libraries separately. Those binaries are excluded from the repository.

## AgentDojo

[AgentDojo](https://github.com/ethz-spylab/agentdojo) 0.1.35 provides the simulated suites, task definitions, tools and benchmark scorers. Fenced uses the v1.2.2 benchmark selection and includes examples derived from these simulations. The notice below comes from the installed 0.1.35 distribution.

```text
MIT License

Copyright (c) 2024 Edoardo Debenedetti, Jie Zhang, Mislav Balunovic, Luca Beurer-Kellner, Marc Fischer, and Florian Tramèr

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
