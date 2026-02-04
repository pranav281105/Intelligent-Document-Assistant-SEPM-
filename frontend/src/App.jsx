/**
 * App.jsx - Main Application Component
 * 
 * This is the root component of the Intelligent Document Assistant.
 * It provides the main layout structure with:
 * - Header with title and description
 * - Main card containing the URL form
 * - Feature highlights
 * - Footer
 */

import UrlForm from './components/UrlForm';

/**
 * App Component
 * 
 * Root component that composes the application layout
 */
function App() {
    return (
        <div className="app">
            {/* Header Section */}
            <header className="header">
                <div className="header__icon">📚</div>
                <h1 className="header__title">Intelligent Document Assistant</h1>
                <p className="header__subtitle">
                    Convert DeepWiki project pages into professional,
                    academic-grade Word documents with a single click.
                </p>
            </header>

            {/* Main Content Card */}
            <main className="main-card">
                <UrlForm />

                {/* Feature Highlights */}
                <div className="features">
                    <div className="feature">
                        <span className="feature__icon">📝</span>
                        <span className="feature__text">Structured Sections</span>
                    </div>
                    <div className="feature">
                        <span className="feature__icon">🖼️</span>
                        <span className="feature__text">Preserved Images</span>
                    </div>
                    <div className="feature">
                        <span className="feature__icon">💻</span>
                        <span className="feature__text">Code Formatting</span>
                    </div>
                    <div className="feature">
                        <span className="feature__icon">📄</span>
                        <span className="feature__text">Word Export</span>
                    </div>
                </div>
            </main>

            {/* Footer */}
            <footer className="footer">
                <p>
                    Intelligent Document Assistant v1.0.0
                    <br />
                    Built with FastAPI & React
                </p>
            </footer>
        </div>
    );
}

export default App;
