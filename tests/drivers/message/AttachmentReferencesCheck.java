package io.github.kituin.chatimage.message;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.ChatImageCode.ImageMatch;

import java.util.List;

/** EssentialsX Chat replaces the last dot in both bare V2 references and CICode URL fields. */
public final class AttachmentReferencesCheck {
    private static final String ID = "ci://0123456789abcdef0123456789abcdef";
    private static final String REF = ID + " gif";

    public static void main(String[] args) {
        ChatImageConfig config = new ChatImageConfig();
        ComponentScanner.Cache cache = new ComponentScanner.Cache();
        config.checkImageUri = true;
        cache.configure(config);
        assert cache.candidate(REF);
        for (String extension : new String[]{"jpg", "png", "jpeg", "jfif", "ico", "webp", "bmp", "gif"}) {
            List<ImageMatch> bare = cache.scan(ID + " " + extension);
            assert bare.size() == 1 && bare.get(0).getDescriptor().getUrl().equals(ID + "." + extension);
        }
        String tag = "[[CICode,name=" + REF + ",url=" + REF + ",nsfw=true]]";
        String other = "[[CICode,url=" + ID + " png,name=second]]";
        String message = "🙂 " + tag + other + " text";
        List<ImageMatch> matches = cache.scan(message);
        assert matches.size() == 2 && cache.scan(message) == matches;
        ImageMatch first = matches.get(0);
        assert first.getDescriptor().getName().equals(REF) && first.getDescriptor().isNsfw();
        assert first.getDescriptor().getUrl().equals(ID + ".gif");
        assert message.substring(first.getStart(), first.getEnd()).equals(tag);
        assert matches.get(1).getStart() == first.getEnd();
        assert matches.get(1).getDescriptor().getUrl().equals(ID + ".png");
        ChatImageCode.Hover hover = new ChatImageCode.Hover();
        assert hover.resolve(AttachmentReferences.forParsing(tag)).isNsfw();
        assert hover.resolve(AttachmentReferences.forParsing(message)) == null;

        for (String invalid : new String[]{ID + ".gif", ID + "  gif", ID + "\tgif", ID + " GIF",
                ID + " zip", ID + "0 gif", ID.substring(0, ID.length() - 1) + " gif",
                REF + ".exe", REF + "/path", REF + "?q=1", REF + "x", "x" + REF,
                "https://example.org/" + REF, "https://example.org/dir&" + REF,
                "file:///" + REF, "http://127.0.0.1:1234/test png",
                "[[CICode,name=" + REF + ",url=https://example.org/test png]]",
                "[[CICode,url=https://example.org/" + REF + "]]", "[[CICode,url=" + REF}) {
            assert AttachmentReferences.forParsing(invalid).equals(invalid) : invalid;
        }
        config.checkImageUri = false;
        config.cqCode = false;
        cache.configure(config);
        String cq = "[CQ:image,url=" + REF + "]";
        assert cache.scan(REF).isEmpty() && cache.scan(cq).isEmpty();
        assert cache.scan(tag).size() == 1;
        config.cqCode = true;
        cache.configure(config);
        assert cache.scan(cq).get(0).getDescriptor().getUrl().equals(ID + ".gif");
        assert cache.scan("[[CICode,url=" + REF + ",broken]]").isEmpty();
        assert cache.scan("[[CICode,url=" + REF + ",url=" + REF + "]]").isEmpty();

        for (boolean join : new boolean[]{false, true}) {
            ComponentScanner scanner = new ComponentScanner(cache, join);
            int cut = tag.lastIndexOf(" gif");
            ComponentScanner.Span start = scanner.append(tag.substring(0, cut));
            ComponentScanner.Span end = scanner.append(tag.substring(cut));
            scanner.boundary();
            assert start.matches.size() == (join ? 1 : 0);
            assert end.matches.size() == start.matches.size();
        }
    }
}
