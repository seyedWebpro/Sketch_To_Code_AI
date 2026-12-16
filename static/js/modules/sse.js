/**
 * Parses Server-Sent Events (SSE) from a fetch Response body.
 */
export async function readSseStream(response, onEvent) {
    const reader = response.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';

    while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const frames = buffer.split(/\r?\n\r?\n/);
        buffer = frames.pop() || '';

        for (const frame of frames) {
            for (const line of frame.split(/\r?\n/)) {
                if (!line.startsWith('data:')) continue;
                const rawJson = line.slice(5).trim();
                if (!rawJson) continue;
                try {
                    onEvent(JSON.parse(rawJson));
                } catch (e) {
                    console.warn('Skipped malformed SSE event:', e);
                }
            }
        }
    }

    if (buffer.trim()) {
        for (const line of buffer.split(/\r?\n/)) {
            if (!line.startsWith('data:')) continue;
            const rawJson = line.slice(5).trim();
            if (!rawJson) continue;
            try {
                onEvent(JSON.parse(rawJson));
            } catch (e) {
                console.warn('Skipped trailing SSE event:', e);
            }
        }
    }
}
