package io.github.kituin.chatimage.message;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.ChatImageCode.ChatImageCodeTool;
import io.github.kituin.ChatImageCode.ImageAccess;

import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Read-only compatibility for chat filters that replace an attachment's dot with one space. */
public final class AttachmentReferences {
    private static final String SPACED = "ci://[0-9a-f]{32} [a-z]{3,4}";
    // Only repair standalone bare tokens. A ci:// string inside another URL can be part of its path.
    private static final Pattern TOKEN = Pattern.compile("\\[\\[CICode,|\\[CQ:image,|(?<!\\S)" + SPACED
            + "(?![\\w/?#-]|\\.\\w)");
    private static final Pattern URL_FIELD = Pattern.compile(",\\s*url\\s*=\\s*(" + SPACED + ")\\s*(?=,|$)");

    private AttachmentReferences() {}

    /** Preserve UTF-16 offsets into the original components and leave signed chat and history untouched. */
    public static String forParsing(String text) {
        if (text.indexOf(' ') < 0 || !text.contains("ci://")) return text;
        StringBuilder repaired = null;
        Matcher token = TOKEN.matcher(text);
        while (token.find()) {
            int start = token.start();
            int end = token.end();
            if (text.charAt(start) == '[') {
                // Reserve tags just like MessageParser. Never change an image name, caption or HTTP path.
                Pattern syntax = text.startsWith("[[", start) ? ChatImageCode.pattern : ChatImageCodeTool.cqPattern;
                Matcher tag = syntax.matcher(text).region(start, text.length());
                if (!tag.lookingAt()) break;
                token.region(tag.end(), text.length());
                Matcher field = URL_FIELD.matcher(text).region(tag.start(1) - 1, tag.end(1));
                if (!field.find()) continue;
                start = field.start(1);
                end = field.end(1);
            }
            String ref = text.substring(start, end);
            if (!ImageAccess.isAttachment(ref.replace(' ', '.'))) continue;
            if (repaired == null) repaired = new StringBuilder(text);
            repaired.setCharAt(start + ref.indexOf(' '), '.');
        }
        return repaired == null ? text : repaired.toString();
    }
}
