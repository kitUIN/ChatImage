package io.github.kituin.chatimage.message;

import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.ChatImageCode.ImageMatch;
import io.github.kituin.ChatImageCode.MessageParser;
import io.github.kituin.ChatImageCode.ParseOptions;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;

/** Maps matches in a run of literal text back to individual occurrences in the component tree. */
final class ComponentScanner {
    // Never key edits by component identity. The same component can occur at two different offsets.
    static final class Span {
        final String text;
        final int start;
        boolean link;
        ImageMatch deferred;
        List<ImageMatch> matches = Collections.emptyList();

        Span(String text, int start) {
            this.text = text;
            this.start = start;
        }

        int end() {
            return start + text.length();
        }

        void include(ImageMatch match) {
            if (matches.isEmpty()) matches = new ArrayList<>(1);
            matches.add(match);
        }
    }

    /** Client-thread cache. Keys can expire with chat history, values never reference game objects. */
    static final class Cache {
        private final Map<String, List<ImageMatch>> entries = new WeakHashMap<>();
        private ParseOptions options;

        void clear() {
            entries.clear();
            options = null;
        }

        void configure(ChatImageConfig config) {
            if (options == null || options.recognizeCq != config.cqCode
                    || options.recognizeUris != config.checkImageUri) {
                entries.clear();
                options = new ParseOptions(config.cqCode, config.checkImageUri);
            }
        }

        boolean candidate(String text) {
            return MessageParser.mayContainImage(text, options)
                    || (options.recognizeUris && text.contains("ci://"));
        }

        List<ImageMatch> scan(String text) {
            if (!candidate(text)) return Collections.emptyList();
            List<ImageMatch> matches = entries.get(text);
            if (matches == null) {
                matches = MessageParser.scan(AttachmentReferences.forParsing(text), options);
                if (text.length() <= 4096 && entries.size() < 128) entries.put(text, matches);
            }
            return matches;
        }
    }

    private final Cache cache;
    private final boolean join;
    private final List<Span> run = new ArrayList<>();
    private StringBuilder joined;

    ComponentScanner(Cache cache, boolean join) {
        this.cache = cache;
        this.join = join;
    }

    Span append(String text) {
        if (text.isEmpty()) return null;
        if (!run.isEmpty() && joined == null) joined = new StringBuilder(run.get(0).text);
        Span span = new Span(text, joined == null ? 0 : joined.length());
        if (joined != null) joined.append(text);
        run.add(span);
        return span;
    }

    /** Always reserve entire tags, even when conversion across components is disabled. */
    void boundary() {
        if (run.isEmpty()) return;
        String text = joined == null ? run.get(0).text : joined.toString();
        int index = 0;
        matches: for (ImageMatch match : cache.scan(text)) {
            while (run.get(index).end() <= match.getStart()) index++;
            if (!join && match.getEnd() > run.get(index).end()) continue;
            int first = index;
            while (match.getEnd() > run.get(index).end()) index++;
            Span button = null;
            for (int i = first; i <= index; i++) {
                Span span = run.get(i);
                if (!span.link) continue;
                // Never discard a second clickable label (for example in the name field).
                if (button != null) continue matches;
                button = span;
            }
            if (button != null) {
                // A button may replace one complete URL, never a fragment, another field or a CQ tag.
                if (!button.text.equals(match.getDescriptor().getUrl())) continue;
                if (match.getType() == ImageMatch.Type.URI) {
                    if (match.getStart() != button.start || match.getEnd() != button.end()) continue;
                } else if (match.getType() == ImageMatch.Type.CICODE && text.startsWith(",url=", button.start - 5)) {
                    run.get(first).deferred = match;
                } else {
                    continue;
                }
            }
            for (int i = first; i <= index; i++) run.get(i).include(match);
        }
        run.clear();
        joined = null;
    }
}
