# Intelligent Document Assistant

A web-based application that converts DeepWiki project pages into professional, academic-grade Microsoft Word documents.

## 🎯 Features

- **Automated Content Extraction**: Extracts headings, paragraphs, lists, code blocks, and images from DeepWiki pages
- **Smart Section Organization**: Automatically organizes content into academic sections (Introduction, Problem Statement, Architecture, etc.)
- **Image Preservation**: Embeds original diagrams and images directly into the document (Strategy A - no regeneration)
- **Professional Formatting**: Applies academic styles with proper headings, body text, and code formatting
- **One-Click Download**: Generates and downloads `.docx` files instantly

## 🏗️ Architecture

```
intelligent-document-assistant/
│
├── backend/
│   ├── main.py           # FastAPI application entry point
│   ├── extractor.py      # HTML content extraction (BeautifulSoup)
│   ├── parser.py         # Content organization into sections
│   ├── doc_generator.py  # Word document generation (python-docx)
│   └── utils.py          # Helper functions and utilities
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx                    # Main application component
│   │   ├── main.jsx                   # React entry point
│   │   ├── index.css                  # Global styles
│   │   └── components/
│   │       └── UrlForm.jsx            # URL input form component
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
│
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## 🚀 Getting Started

### Prerequisites

- **Python 3.9+**
- **Node.js 18+**
- **npm or yarn**

### Backend Setup

1. **Navigate to the project directory:**
   ```bash
   cd intelligent-document-assistant
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the backend server:**
   ```bash
   cd backend
   uvicorn main:app --reload --port 8000
   ```
   
   The API will be available at `http://localhost:8000`
   
   API documentation: `http://localhost:8000/docs`

### Frontend Setup

1. **Open a new terminal and navigate to frontend:**
   ```bash
   cd intelligent-document-assistant/frontend
   ```

2. **Install Node.js dependencies:**
   ```bash
   npm install
   ```

3. **Start the development server:**
   ```bash
   npm run dev
   ```
   
   The frontend will be available at `http://localhost:3000`

## 📝 Usage

1. Open `http://localhost:3000` in your browser
2. Enter a DeepWiki project URL (e.g., `https://deepwiki.com/owner/repository`)
3. Click "Generate Document"
4. Wait for processing (content extraction → organization → document generation)
5. The Word document will be automatically downloaded

## 🔌 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Root endpoint with API info |
| `/api/health` | GET | Health check |
| `/api/generate` | POST | Generate Word document from URL |
| `/api/preview` | POST | Preview extracted content structure |

### Example Request

```bash
curl -X POST http://localhost:8000/api/generate \
  -H "Content-Type: application/json" \
  -d '{"url": "https://deepwiki.com/owner/repository"}' \
  --output document.docx
```

## 🛠️ Technology Stack

### Backend
- **FastAPI** - High-performance web framework
- **BeautifulSoup4** - HTML parsing and content extraction
- **python-docx** - Microsoft Word document generation
- **Requests** - HTTP client for fetching web content
- **Uvicorn** - ASGI server

### Frontend
- **React 18** - UI component library
- **Vite** - Fast build tool and dev server
- **Vanilla CSS** - Custom styling with CSS variables

## 📄 Generated Document Structure

The generated Word document includes:

1. **Title** - Document main heading
2. **Introduction** - Project overview
3. **Problem Statement** - Challenges addressed
4. **Objectives** - Project goals
5. **Architecture** - System design with diagrams
6. **Tech Stack** - Technologies used
7. **Implementation** - Code and setup details
8. **Conclusion** - Summary and future work

### Formatting Applied:
- **Headings**: Arial, bold, dark blue color
- **Body Text**: Times New Roman, 12pt
- **Code Blocks**: Courier New, 10pt, gray background
- **Images**: Centered with auto-captions (Figure 1, Figure 2...)

## ⚠️ Important Notes

### Strategy A - Image Handling
This application follows **Strategy A** for image handling:
- ✅ Images are downloaded as-is from the source
- ✅ Images are embedded directly into the document
- ✅ Original image quality is preserved
- ❌ Images are NOT regenerated or modified
- ❌ NO AI processing is applied to images

### Limitations
- Requires the source URL to be publicly accessible
- Large pages may take longer to process
- Some complex layouts may not be perfectly extracted

## 🧪 Testing

### Test Backend API
```bash
# Health check
curl http://localhost:8000/api/health

# Preview content extraction
curl -X POST http://localhost:8000/api/preview \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
```

### Test Frontend
Open `http://localhost:3000` and enter a test URL.

## 📜 License

This project is for academic and personal use only.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request
