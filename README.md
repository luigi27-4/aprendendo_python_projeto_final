# MyOllama Mobile

![Platform](https://img.shields.io/badge/Platform-Android-3DDC84)
![Language](https://img.shields.io/badge/Language-Python-3776AB)
![Framework](https://img.shields.io/badge/Framework-Flet-555555)
![Status](https://img.shields.io/badge/Status-In%20Development-yellow)

## Overview

MyOllama Mobile is an artificial intelligence project focused on bringing local language models and AI agents to Android devices. Built around Python, Flet, and the MyOllama ecosystem, the project aims to provide an accessible, privacy-oriented alternative to cloud-based AI services.

The primary objective is to enable on-device AI inference, intelligent assistance, and local file interactions without relying on external AI APIs for core functionality.

## Planned Features

- On-device language model inference.
- Conversational AI with persistent chat history.
- Offline operation after required components and models are installed.
- AI agents with user-authorized access to local files.
- Model management and configurable inference parameters.
- Support for compatible GGUF models.
- Mobile-optimized user interface.
- Android APK distribution.

## Technology Stack

| Technology | Purpose |
| --- | --- |
| Python | Application logic and backend |
| Flet | Cross-platform user interface |
| MyOllama | Model and inference integration |
| GGUF | Target language model format |
| Android | Target operating system |

## Target System Requirements

| Component | Recommended specification |
| --- | --- |
| Operating system | Android |
| CPU architecture | ARM64 |
| RAM | 4–6 GB or more |
| Storage | Depends on the runtime and selected models |
| Internet connection | Required for initial component and model downloads |

These are preliminary targets. Actual compatibility, memory usage, and inference performance depend on the device, runtime, and selected model.

## Architecture

The project is intended to separate the mobile interface, application logic, local inference runtime, model management, and agent tools. This modular approach is intended to simplify maintenance, testing, and future platform-specific optimizations.

## Privacy and Security

MyOllama Mobile is designed around local processing. The goal is to keep conversations, inference, and file operations on the user's device whenever possible. Agent access to files should be limited to user-authorized locations and operations.

## Roadmap

- [ ] Mobile application interface
- [ ] Android-compatible local inference integration
- [ ] Model management and GGUF compatibility
- [ ] Conversation history and settings
- [ ] AI agent and permission-controlled file tools
- [ ] Memory and inference performance optimization
- [ ] Android APK packaging and device testing
- [ ] First stable release

## Installation

Installation and build instructions will be documented once a reproducible Android build and supported runtime configuration are available.

## Contributing

Contributions are welcome. To contribute, open an issue to report a bug, propose a feature, or discuss an architectural improvement. Pull requests should include a clear description of the changes and relevant testing information.

## Development Status

MyOllama Mobile is under active development. The features and system requirements described above represent project goals and may change as implementation and compatibility testing progress. Production readiness and device compatibility have not yet been established.
