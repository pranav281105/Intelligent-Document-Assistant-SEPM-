/**
 * UrlForm.jsx - URL Input Form Component
 * 
 * This component handles:
 * - URL input with validation
 * - Form submission to the backend API
 * - Display of processing status
 * - Triggering file downloads
 */

import { useState } from 'react';

/**
 * URL validation regex pattern
 * Matches standard HTTP/HTTPS URLs
 */
const URL_PATTERN = /^https?:\/\/.+/i;

/**
 * UrlForm Component
 * 
 * @param {Object} props - Component props
 * @param {Function} props.onStatusChange - Callback for status updates
 */
function UrlForm({ onStatusChange }) {
    // Component State
    const [url, setUrl] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [status, setStatus] = useState(null); // { type: 'success'|'error'|'processing', message: string }
    const [error, setError] = useState('');

    /**
     * Validate the URL input
     * @param {string} inputUrl - URL to validate
     * @returns {boolean} - True if valid
     */
    const validateUrl = (inputUrl) => {
        if (!inputUrl.trim()) {
            setError('Please enter a URL');
            return false;
        }

        if (!URL_PATTERN.test(inputUrl)) {
            setError('Please enter a valid URL starting with http:// or https://');
            return false;
        }

        setError('');
        return true;
    };

    /**
     * Handle input change
     * @param {Event} e - Input change event
     */
    const handleInputChange = (e) => {
        const value = e.target.value;
        setUrl(value);

        // Clear error when user starts typing
        if (error) {
            setError('');
        }
    };

    /**
     * Handle form submission
     * @param {Event} e - Form submit event
     */
    const handleSubmit = async (e) => {
        e.preventDefault();

        // Validate input
        if (!validateUrl(url)) {
            return;
        }

        setIsLoading(true);
        setStatus({ type: 'processing', message: 'Extracting content and generating document...' });

        try {
            // Make API request
            const response = await fetch('/api/generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ url: url.trim() }),
            });

            // Check for errors
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.detail || `Request failed with status ${response.status}`);
            }

            // Get filename from Content-Disposition header
            const contentDisposition = response.headers.get('Content-Disposition');
            let filename = 'document.docx';

            if (contentDisposition) {
                const filenameMatch = contentDisposition.match(/filename="?([^"]+)"?/);
                if (filenameMatch) {
                    filename = filenameMatch[1];
                }
            }

            // Create blob and trigger download
            const blob = await response.blob();
            const downloadUrl = window.URL.createObjectURL(blob);

            const link = document.createElement('a');
            link.href = downloadUrl;
            link.download = filename;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);

            // Clean up
            window.URL.revokeObjectURL(downloadUrl);

            // Success status
            setStatus({ type: 'success', message: `Document "${filename}" downloaded successfully!` });

        } catch (err) {
            console.error('Generation error:', err);
            setStatus({
                type: 'error',
                message: err.message || 'Failed to generate document. Please try again.'
            });
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <form className="url-form" onSubmit={handleSubmit}>
            {/* URL Input */}
            <div className="form-group">
                <label className="form-group__label" htmlFor="url-input">
                    DeepWiki Project URL
                </label>
                <div className="form-group__input-wrapper">
                    <span className="form-group__icon">🔗</span>
                    <input
                        id="url-input"
                        type="text"
                        className="form-group__input"
                        placeholder="https://deepwiki.com/owner/repository"
                        value={url}
                        onChange={handleInputChange}
                        disabled={isLoading}
                        autoComplete="url"
                        autoFocus
                    />
                </div>
                {error && (
                    <span className="form-group__error" style={{ color: 'var(--color-error)', fontSize: '0.85rem' }}>
                        {error}
                    </span>
                )}
            </div>

            {/* Submit Button */}
            <button
                type="submit"
                className="btn btn--primary"
                disabled={isLoading || !url.trim()}
            >
                {isLoading ? (
                    <>
                        <span className="btn__spinner"></span>
                        Generating...
                    </>
                ) : (
                    <>
                        📄 Generate Document
                    </>
                )}
            </button>

            {/* Status Message */}
            {status && (
                <div className={`status status--${status.type}`}>
                    <span className="status__icon">
                        {status.type === 'processing' && '⏳'}
                        {status.type === 'success' && '✅'}
                        {status.type === 'error' && '❌'}
                    </span>
                    <span>{status.message}</span>
                </div>
            )}
        </form>
    );
}

export default UrlForm;
