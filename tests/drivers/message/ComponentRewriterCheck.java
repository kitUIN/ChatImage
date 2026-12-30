package io.github.kituin.chatimage.message;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.ChatImageCode.ChatImageConfig;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** A small component tree with the same mutable siblings and shared translation arguments as Minecraft. */
public final class ComponentRewriterCheck extends ComponentRewriter<ComponentRewriterCheck.Node,
        ComponentRewriterCheck.Node, String> {
    private static final String URL = "https://example.org/test.png";
    private static final String CODE = "[[CICode,url=" + URL + "]]";
    private final ChatImageConfig config = new ChatImageConfig();
    private final ChatImageCode.Hover hoverCache = new ChatImageCode.Hover();

    static final class Node {
        final Object value;
        final String style;
        final List<Node> children = new ArrayList<>();

        Node(Object value, String style, Node... children) {
            this.value = value;
            this.style = style;
            Collections.addAll(this.children, children);
        }

        ChatImageCode firstImage() {
            return (ChatImageCode) children.get(0).value;
        }

        String visible() {
            StringBuilder text = new StringBuilder(value instanceof ChatImageCode ? "<image>" : (String) value);
            for (Node child : children) text.append(child.visible());
            return text.toString();
        }

        ChatImageCode findImage() {
            if (value instanceof ChatImageCode) return (ChatImageCode) value;
            for (Node child : children) {
                ChatImageCode found = child.findImage();
                if (found != null) return found;
            }
            return null;
        }
    }

    private ComponentRewriterCheck() {
        super(Node.class);
    }

    @Override List<Node> siblings(Node node) { return node.children; }
    @Override String literalText(Node node) { return node.value instanceof String ? (String) node.value : null; }
    @Override Translation translation(Node node) {
        return node.value instanceof Translation ? (Translation) node.value : null;
    }
    @Override String imageStyle(String own, String parent) {
        return own.isEmpty() && parent != null ? parent : own;
    }
    @Override boolean isLocalPlayer(Node sender) { return sender.value.equals("me"); }
    @Override String style(Node node) { return node.style; }
    @Override String imageHover(String own, String parent) {
        return hoverCache.resolve(own) == null ? null : own;
    }
    @Override boolean hasAction(String style) {
        return style.startsWith("open:") || style.startsWith("command:") || style.startsWith("hover:");
    }
    @Override String linkTarget(String style) { return style.startsWith("open:") ? style.substring(5) : null; }
    @Override Node image(ChatImageCode image, String style) { return new Node(image, style); }
    @Override Node literal(String text, String style) { return new Node(text, style); }
    @Override Node translated(Translation source, Object[] args, String style) {
        return new Node(new Translation(source.key, args, source.fallback), style);
    }
    @Override Node copy(Node node, String style) {
        return new Node(node.value, style, node.children.toArray(new Node[0]));
    }
    @Override void append(Node node, Node child) { node.children.add(child); }

    private void preserveOriginals() {
        Node first = new Node("untouched.", "a");
        Node untouched = new Node("[[CICode,name=missing-url]]", "b", first);
        assert rewrite(untouched, config) == untouched;
        Node last = new Node("last", "c");
        Node image = new Node(CODE, "bold");
        Node message = new Node("root", "base", first, image, last);
        Node result = rewrite(message, config);
        assert result != message && result.children.get(0) == first && result.children.get(2) == last;
        assert message.children.get(1) == image && image.children.isEmpty();
        assert result.children.get(1).firstImage().getUrl().equals(URL);
        Node click = new Node("parent", "link", new Node("child", "", new Node(CODE, "")));
        Node converted = rewrite(click, config).children.get(0);
        assert converted.style.isEmpty();
        assert converted.children.get(0).children.get(0).style.equals("link");
        Node hover = new Node("caption", CODE, last);
        assert rewrite(hover, config) == hover;
        assert hover.style.equals(CODE) && hover.children.get(0) == last;
    }

    private void splitTags() {
        config.checkImageUri = false;
        Node link = new Node(URL, "link");
        Node end = new Node("]] after", "end");
        Node message = new Node("before [", "start", new Node("[CICode,url=", "body"), link, end);
        config.experimentalTextComponentCompatibility = false;
        assert rewrite(message, config) == message;
        config.experimentalTextComponentCompatibility = true;
        Node result = rewrite(message, config);
        assert result.children.size() == 3;
        assert result.children.get(0).value.equals("before ");
        assert result.children.get(1).style.equals("start");
        assert ((ChatImageCode) result.children.get(1).value).getUrl().equals(URL);
        assert result.children.get(2).value.equals(" after") && result.children.get(2).style.equals("end");
        assert message.children.size() == 3 && message.children.get(1) == link && message.children.get(2) == end;
        Node invalid = new Node("[[CICode,url=", "a", new Node("invalid]]", "b"));
        assert rewrite(invalid, config) == invalid;
        Node nested = new Node("[[CICode,url=", "a", new Node(URL, "b", end));
        Node joined = rewrite(nested, config);
        assert joined.firstImage().getUrl().equals(URL);
        assert joined.children.get(1).children.get(0).value.equals(" after");
        config.checkImageUri = true;
    }

    private void translations() {
        Node sender = new Node("me", "sender", new Node(CODE, "name"));
        Object[] args = {sender, CODE, new Node(CODE, "nested"), CODE};
        Node chat = new Node(new Translation("chat.type.text", args, "fallback"), "base", new Node(CODE, "other"));
        Node rewritten = rewrite(chat, config);
        Translation result = translation(rewritten);
        assert result.args != args && args[1] == CODE && result.args[0] == sender && result.args[3] == CODE;
        assert result.fallback.equals("fallback") && result.key.equals("chat.type.text");
        assert ((Node) result.args[1]).firstImage().isSendFromSelf();
        assert ((Node) result.args[1]).style.equals("base");
        assert ((Node) result.args[2]).firstImage().isSendFromSelf();
        assert !rewritten.children.get(0).firstImage().isSendFromSelf();
        String[] typed = {"player", CODE};
        Node raw = new Node(new Translation("chat.type.text", typed, null), "");
        assert ((Node) translation(rewrite(raw, config)).args[1]).firstImage().getUrl().equals(URL);
        assert typed[1].equals(CODE);
        Node other = new Node(new Translation("other", new Object[]{CODE, chat}, null), "base");
        Translation nested = translation(rewrite(other, config));
        assert nested.args[0] == CODE && nested.args[1] != chat;
        Node separated = new Node(new Translation("other", new Object[]{
                new Node("[[CICode,url=", ""), new Node(URL + "]]", "")}, null), "");
        config.checkImageUri = false;
        assert rewrite(separated, config) == separated;
        config.checkImageUri = true;
    }

    private void fragmented() {
        String open = "[[CICode,url=";
        String end = ",name=secret,nsfw=true]]";
        String code = open + URL + end;
        Node link = new Node(URL, "link");
        Node broken = new Node(open, "a", link, new Node(",broken]]", "b"));
        Node unfinished = new Node(open, "a", link);
        Node split = new Node(open, "a", link, new Node(end, "b"));
        Node cq = new Node("[CQ:image,url=", "a", link, new Node("]", "b"));
        for (boolean join : new boolean[]{false, true}) {
            config.experimentalTextComponentCompatibility = join;
            assert rewrite(broken, config) == broken;
            assert rewrite(unfinished, config) == unfinished;
            config.cqCode = false;
            assert rewrite(cq, config) == cq;
            config.cqCode = true;
            assert rewrite(cq, config).visible().equals(join ? "<image>" : cq.visible());
            assert rewrite(split, config).visible().equals(join ? "<image>" : code);
            assert rewrite(new Node(code, ""), config).firstImage().isNsfw();
        }
        // Cut at every pair of offsets, including inside both delimiters. Alternate
        // sibling and child layouts. The same text also exercises cached offsets.
        for (int i = 1; i < code.length(); i++) {
            for (int j = i + 1; j < code.length(); j++) {
                Node tail = new Node(code.substring(j) + " 後", "tail");
                Node middle = new Node(code.substring(i, j), "middle");
                Node tree = new Node("🙂 " + code.substring(0, i), "first", middle);
                (j % 2 == 0 ? tree : middle).children.add(tail);
                Node result = rewrite(tree, config);
                assert result.visible().equals("🙂 <image> 後") : i + "/" + j;
                assert result.findImage().isNsfw() && result.findImage().getName().equals("secret");
                assert tree.visible().equals("🙂 " + code + " 後");
            }
        }
        Node shared = new Node(open, "a", link, new Node(end + " / ", "b"), link);
        Node result = rewrite(shared, config);
        assert result.visible().equals("<image> / <image>");
        assert result.findImage().isNsfw();
        assert !result.children.get(2).findImage().isNsfw();
        assert shared.children.get(0) == link && shared.children.get(2) == link;
        Node multiple = new Node(open, "a", new Node(URL + end + " | " + open, "b"),
                new Node(URL + end + CODE + " tail", "c"));
        assert rewrite(multiple, config).visible().equals("<image> | <image><image> tail");
        Node splitUrl = new Node("see https://example.", "a", new Node("org/test.png?x=1", "b"));
        assert rewrite(splitUrl, config).findImage().getUrl().equals(URL + "?x=1");
        config.experimentalTextComponentCompatibility = false;
        assert rewrite(splitUrl, config) == splitUrl;
        config.experimentalTextComponentCompatibility = true;
    }

    private void protectCaptions() {
        for (String tooltip : new String[]{"sample " + CODE, CODE + " note", CODE + CODE, CODE + "!"}) {
            assert imageHover(tooltip, null) == null;
            Node help = new Node("help", tooltip);
            assert rewrite(help, config) == help;
        }
        Node caption = new Node("caption", CODE, new Node("https://example.org/different.png", ""));
        Node result = rewrite(caption, config);
        assert result == caption && rewrite(result, config) == result;
        assert hoverCache.resolve(result.style).getUrl().equals(URL);
        Node nativeImage = new Node(URL, "[[CICode,url=https://example.org/other.png]]", new Node(CODE, ""));
        assert rewrite(nativeImage, config) == nativeImage;
        Node boundary = new Node("[[CICode,url=", "a", nativeImage, new Node("]]", "b"));
        assert rewrite(boundary, config) == boundary;
    }

    private static Node button(String url, String label) {
        return new Node("", "open:" + url,
                new Node("", "aqua", new Node("[", ""), new Node("", "yellow", new Node(label, "bold"))),
                new Node("", ""), new Node("", "aqua", new Node("]", "")));
    }

    private void pluginComponents() {
        String url = "http://127.0.0.1:5215/ok-ba79e0.png";
        assert showsTarget("网站: " + url + "\n点击进入", url) && showsTarget("打开链接: " + url, url);
        assert !showsTarget("网站: " + url + ".evil", url);
        assert !showsTarget("网站: " + url + "?extra", url);
        assert !showsTarget("https://example.org/redirect/" + url, url);
        assert !showsTarget("网站: " + URL, url);
        Node prefix = new Node("player: ", "command:reply");
        Node tail = new Node(" after", "hover:timestamp");
        Node ip = new Node("127.0.0.1", "copy:ip");
        Node split = new Node("", "", prefix, new Node("", "",
                new Node("pass http://", "gray"), ip, new Node("", "",
                new Node(":5215/", "gray"), new Node("ok-ba79e0.png", "open:http://ok-ba79e0.png"))), tail);
        Node result = rewrite(split, config);
        assert result.visible().equals("player: pass <image> after");
        assert result.findImage().getUrl().equals(url);
        assert result.children.get(0) == prefix && result.children.get(2) == tail;
        assert split.visible().equals("player: pass " + url + " after");
        Node link = button(url, "链接");
        Node tag = new Node("before [[CICode,url=", "", link, new Node(",name=secret,nsfw=true]]", ""), tail);
        Node tagResult = rewrite(tag, config);
        assert tagResult.visible().equals("before <image> after");
        assert tagResult.findImage().getUrl().equals(url) && tagResult.findImage().isNsfw();
        assert tagResult.findImage().getName().equals("secret");
        assert tagResult.children.get(1).style.equals(link.style);
        assert tag.children.get(0) == link && link.visible().equals("[链接]");
        Node site = button(url, "网站");
        Node bare = new Node("pass ", "", site, tail);
        Node preview = rewrite(bare, config);
        assert preview.visible().equals("pass <image>[网站] after");
        assert preview.findImage().getUrl().equals(url);
        assert preview.children.get(0).children.get(0) == site;

        config.checkImageUri = false;
        assert rewrite(bare, config) == bare && rewrite(split, config) == split;
        assert rewrite(tag, config).findImage().isNsfw();
        config.checkImageUri = true;
        config.experimentalTextComponentCompatibility = false;
        assert rewrite(bare, config) == bare && rewrite(tag, config) == tag && rewrite(split, config) == split;
        config.experimentalTextComponentCompatibility = true;

        Node action = button(url, "链接");
        action.children.add(new Node("", "command:reply"));
        for (Node original : new Node[]{
                new Node("http://127.0.0.", "", new Node(" 1:5215/test.png", "")),
                new Node("[[CICode,url=", "", link), new Node("[[CICode,url=", "", link, new Node(",broken]]", "")),
                new Node("[[CICode,name=", "", link, new Node(",url=" + URL + "]]", "")),
                new Node("[[CICode,url=", "", link, new Node(",name=", ""), site, new Node("]]", "")),
                new Node("[[CICode,name=", "", site, new Node(",url=", ""), link, new Node("]]", "")),
                new Node("[[CICode,url=", "", link, new Node(",name=", ""), button(URL, "链接"), new Node("]]", "")),
                new Node("[CQ:image,url=", "", link, new Node("]", "")),
                new Node("prefix ", "", site, new Node("?extra=query", "")),
                button("file:///local.png", "链接"), button("https://example.org/index.html", "网站"),
                button(URL + ",nsfw=false", "链接"), button(URL, "https://elsewhere.example"),
                new Node("", "command:" + url, new Node("[链接]", "")), action
        }) {
            assert rewrite(original, config) == original : original.visible();
        }
    }

    private void parserOptions() {
        Node cq = new Node("[CQ:image,url=" + URL + "]", "cq");
        Node url = new Node(URL, "url");
        config.cqCode = false;
        config.checkImageUri = false;
        assert rewrite(cq, config) == cq && rewrite(url, config) == url;
        config.cqCode = true;
        assert rewrite(cq, config).firstImage().getUrl().equals(URL);
        config.checkImageUri = true;
        assert rewrite(url, config).firstImage().getUrl().equals(URL);
    }

    private void cachedMatchesOnly() {
        ComponentScanner.Cache cache = new ComponentScanner.Cache();
        cache.configure(config);
        List<?> matches = cache.scan(URL);
        assert matches.size() == 1 && cache.scan(URL) == matches;
        config.checkImageUri = false;
        cache.configure(config);
        assert cache.scan(URL).isEmpty();
        config.checkImageUri = true;
        cache.configure(config);
        assert cache.scan(URL) != matches;
        matches = cache.scan(CODE);
        cache.clear();
        cache.configure(config);
        assert cache.scan(CODE) != matches;

        Node red = new Node(CODE, "red");
        Node blue = new Node(CODE, "blue");
        Node first = rewrite(red, config).children.get(0);
        Node second = rewrite(blue, config).children.get(0);
        assert first.value != second.value && first.style.equals("red") && second.style.equals("blue");
    }

    public static void main(String[] args) {
        ComponentRewriterCheck check = new ComponentRewriterCheck();
        check.preserveOriginals();
        check.splitTags();
        check.translations();
        check.parserOptions();
        check.fragmented();
        check.pluginComponents();
        check.protectCaptions();
        check.cachedMatchesOnly();
    }
}
