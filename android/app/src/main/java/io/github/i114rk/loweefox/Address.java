package io.github.i114rk.loweefox;

import java.net.URI;
import java.net.URLEncoder;
import java.util.Locale;

final class Address {
    static boolean web(String url) {
        if (url == null || url.indexOf('\\') >= 0) return false;
        try {
            URI uri = URI.create(url);
            return ("https".equalsIgnoreCase(uri.getScheme()) || "http".equalsIgnoreCase(uri.getScheme()))
                    && uri.getRawAuthority() != null && !uri.getRawAuthority().contains("@");
        } catch (IllegalArgumentException invalid) {
            return false;
        }
    }

    static String resolve(String input) {
        String text = input.trim();
        if (text.isEmpty()) return "";
        if (web(text)) return text;
        String host = text.split("[/:?#]", 2)[0].toLowerCase(Locale.ROOT);
        if ((host.contains(".") || host.equals("localhost")) && web("https://" + text)) {
            return "https://" + text;
        }
        try {
            return "https://duckduckgo.com/?q=" + URLEncoder.encode(text, "UTF-8");
        } catch (java.io.UnsupportedEncodingException impossible) {
            throw new AssertionError(impossible);
        }
    }
}
