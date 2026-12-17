package io.github.i114rk.loweefox;

import org.junit.Test;
import static org.junit.Assert.*;

public class AddressTest {
    @Test public void addressesAndSearch() {
        assertEquals("https://пример.рф/a?x=3", Address.resolve(" пример.рф/a?x=3 "));
        assertEquals("http://localhost:8000", Address.resolve("http://localhost:8000"));
        assertEquals("https://duckduckgo.com/?q=C%2B%2B+%26+Rust", Address.resolve("C++ & Rust"));
        assertEquals("", Address.resolve("  "));
    }

    @Test public void externalLinksAreOnlyWebPages() {
        assertTrue(Address.web("https://github.com/I114rk/LoweeFox"));
        for (String value : new String[]{null, "file:///data", "javascript:alert(1)",
                "data:text/html,hi", "https:///empty", "https://trusted.example@evil.example"}) {
            assertFalse(Address.web(value));
        }
    }
}
