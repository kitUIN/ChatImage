package io.github.kituin.chatimage.message;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.ChatImageCode.ChatImageCodeTool;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.ChatImageCode.ImageMatch;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.regex.Pattern;

/** Rewrites only changed branches. Components supplied by the game may be shared with chat history. */
abstract class ComponentRewriter<C, M extends C, S> {
    private static final Pattern LINK_LABEL = Pattern.compile("\\[[\\p{L}\\p{N} _-]{1,32}\\]");
    private final ComponentScanner.Cache cache = new ComponentScanner.Cache();
    private final Class<C> componentType;

    ComponentRewriter(Class<C> componentType) {
        this.componentType = componentType;
    }

    static final class Translation {
        final String key;
        final Object[] args;
        final String fallback;

        Translation(String key, Object[] args, String fallback) {
            this.key = key;
            this.args = args;
            this.fallback = fallback;
        }
    }

    abstract List<C> siblings(C component);
    abstract String literalText(C component);
    abstract Translation translation(C component);
    abstract boolean isLocalPlayer(C sender);
    abstract S style(C component);
    /** Return the existing image tooltip style, with any local click handling, or null for ordinary text. */
    abstract S imageHover(S own, S parent);
    abstract boolean hasAction(S style);
    abstract String linkTarget(S style);
    abstract M image(ChatImageCode image, S style);
    abstract M literal(String text, S style);
    abstract M translated(Translation source, Object[] args, S style);
    abstract M copy(C component, S style);
    abstract void append(M component, C child);

    /** Only an image needs explicit inherited values when it supplies a default color or click. */
    S imageStyle(S own, S parent) {
        return own;
    }

    final void clearCache() {
        cache.clear();
    }

    final C rewrite(C message, ChatImageConfig config) {
        cache.configure(config);
        return rewrite(message, config.experimentalTextComponentCompatibility, false, null);
    }

    private C rewrite(C message, boolean join, boolean self, S parent) {
        if (siblings(message).isEmpty()) {
            String text = literalText(message);
            if (text != null && !cache.candidate(text)) {
                S own = style(message);
                S hover = imageHover(own, parent);
                return hover == null || hover == own ? message : copy(message, hover);
            }
        }
        ComponentScanner scanner = new ComponentScanner(cache, join);
        Branch root = collect(message, scanner, join, self, parent);
        scanner.boundary();
        return root.render(self);
    }

    // A branch lives only for this layout pass. Its span may be completed by text in a later sibling.
    private final class Branch {
        final C source;
        final S effective;
        ComponentScanner.Span span;
        List<Branch> children;
        M head;

        Branch(C source, S effective) {
            this.source = source;
            this.effective = effective;
        }

        C render(boolean self) {
            if (span != null && span.link) {
                if (span.matches.isEmpty()) return source;
                ImageMatch match = span.matches.get(0);
                M caption = image(ChatImageCode.lazy(match.getDescriptor(), self), effective);
                // Keep a standalone plugin button with its own tooltip, alongside the preview.
                if (match.getType() == ImageMatch.Type.URI) append(caption, source);
                return caption;
            }
            if (span != null) head = replaceText(span, style(source), effective, self);
            if (children != null) {
                for (int i = 0; i < children.size(); i++) {
                    Branch child = children.get(i);
                    C replacement = child.render(self);
                    if (head == null && replacement != child.source) {
                        head = copy(source, style(source));
                        siblings(head).subList(i, children.size()).clear();
                    }
                    if (head != null && replacement != null) append(head, replacement);
                }
            }
            // Remove fully consumed continuation nodes, retaining any surviving descendants.
            if (span != null && !span.matches.isEmpty() && span.matches.get(0).getStart() < span.start
                    && span.matches.get(0).getEnd() >= span.end() && siblings(head).isEmpty()) return null;
            return head == null ? source : head;
        }
    }

    private Branch collect(C message, ComponentScanner scanner, boolean join, boolean self, S parent) {
        S own = style(message);
        S effective = imageStyle(own, parent);
        Branch branch = new Branch(message, effective);
        // An existing image owns its caption, including a name that happens to be another URL.
        S hover = imageHover(own, parent);
        if (hover != null) {
            scanner.boundary();
            if (hover != own) branch.head = copy(message, hover);
            return branch;
        }

        String text = literalText(message);
        if (text != null) {
            // SweetChat and TrChat can replace a URL with a styled [link] button.
            // Only substitute it in the scanner. An unmatched button stays intact.
            if (join && text.isEmpty() && !siblings(message).isEmpty()) {
                String url = linkTarget(own);
                if (url != null && isLinkLabel(message, url)) {
                    branch.span = scanner.append(url);
                    branch.span.link = true;
                    return branch;
                }
            }
            branch.span = scanner.append(text);
        } else {
            scanner.boundary();
            Translation translation = translation(message);
            if (translation != null) branch.head = replaceTranslation(translation, own, effective, join, self);
        }
        List<C> children = siblings(message);
        if (!children.isEmpty()) {
            branch.children = new ArrayList<>(children.size());
            for (C child : children) branch.children.add(collect(child, scanner, join, self, effective));
        }
        return branch;
    }

    private boolean isLinkLabel(C message, String url) {
        if (!(url.startsWith("http://") || url.startsWith("https://"))
                || !ChatImageCodeTool.uriPattern.matcher(url).matches()
                || url.contains(",") || url.contains("&#") || url.contains("]]")) return false;
        StringBuilder label = new StringBuilder();
        return appendLabel(message, label) && LINK_LABEL.matcher(label).matches();
    }

    /** A plugin link must disclose its complete target, never just a prefix of another URL. */
    static boolean showsTarget(String hint, String url) {
        int start = hint.indexOf(url);
        if (start < 0 || (start > 0 && !Character.isWhitespace(hint.charAt(start - 1)))) return false;
        int end = start + url.length();
        return end == hint.length() || Character.isWhitespace(hint.charAt(end));
    }

    private boolean appendLabel(C message, StringBuilder label) {
        String text = literalText(message);
        if (text == null || text.length() + label.length() > 34) return false;
        label.append(text);
        for (C child : siblings(message)) {
            if (hasAction(style(child)) || !appendLabel(child, label)) return false;
        }
        return true;
    }

    private M replaceText(ComponentScanner.Span span, S style, S effective, boolean self) {
        if (span.matches.isEmpty()) return null;
        ImageMatch first = span.matches.get(0);
        if (span.matches.size() == 1 && first.getStart() < span.start) {
            return literal(span.text.substring(Math.min(first.getEnd(), span.end()) - span.start), style);
        }
        M result = literal("", style);
        int last = 0;
        for (ImageMatch match : span.matches) {
            int start = match.getStart() - span.start;
            if (last < start) append(result, literal(span.text.substring(last, start), style));
            // Plugin links emit their own caption to preserve the original URL click.
            if (start >= 0 && match != span.deferred) {
                append(result, image(ChatImageCode.lazy(match.getDescriptor(), self), effective));
            }
            last = match.getEnd() - span.start;
        }
        if (last < span.text.length()) append(result, literal(span.text.substring(last), style));
        return result;
    }

    private M replaceTranslation(Translation translation, S style, S effective, boolean join, boolean self) {
        Object[] args = translation.args;
        boolean chat = ChatImageCodeTool.checkKey(translation.key) && args.length >= 2;
        if (chat && componentType.isInstance(args[0])) self = isLocalPlayer(componentType.cast(args[0]));
        Object[] changed = null;
        // Each argument is a separate text run. Never scan the sender or translate the format string.
        for (int i = chat ? 1 : 0; i < args.length; i++) {
            Object arg = args[i];
            Object replacement = null;
            if (componentType.isInstance(arg)) {
                replacement = rewrite(componentType.cast(arg), join, self, effective);
            } else if (chat && i == 1 && arg instanceof String) {
                ComponentScanner.Span span = new ComponentScanner.Span((String) arg, 0);
                span.matches = cache.scan(span.text);
                replacement = replaceText(span, style, effective, self);
            }
            if (replacement != null && replacement != arg) {
                // Some mods pass String[] as the varargs array. A clone would reject components.
                if (changed == null) changed = Arrays.copyOf(args, args.length, Object[].class);
                changed[i] = replacement;
            }
        }
        return changed == null ? null : translated(translation, changed, style);
    }
}
