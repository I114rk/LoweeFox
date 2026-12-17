package io.github.i114rk.loweefox;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.View;
import android.view.WindowInsets;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONException;
import org.mozilla.geckoview.GeckoResult;
import org.mozilla.geckoview.GeckoRuntime;
import org.mozilla.geckoview.GeckoSession;
import org.mozilla.geckoview.GeckoSessionSettings;
import org.mozilla.geckoview.GeckoView;
import org.mozilla.geckoview.WebRequestError;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public final class BrowserActivity extends Activity {
    private GeckoRuntime runtime;
    private GeckoView view;
    private EditText address;
    private ProgressBar progress;
    private final List<Tab> tabs = new ArrayList<>();
    private Tab active;
    private SharedPreferences store;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        runtime = GeckoRuntime.getDefault(getApplicationContext());
        store = getSharedPreferences("library", MODE_PRIVATE);
        setContentView(R.layout.browser);
        view = findViewById(R.id.gecko);
        address = findViewById(R.id.url);
        progress = findViewById(R.id.progress);
        View root = findViewById(R.id.root);
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            root.setOnApplyWindowInsetsListener((v, insets) -> {
                var safe = insets.getInsets(WindowInsets.Type.systemBars()
                        | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(safe.left, safe.top, safe.right, safe.bottom);
                return insets;
            });
        }
        address.setOnEditorActionListener((v, action, key) -> {
            if (action != EditorInfo.IME_ACTION_GO && (key == null
                    || key.getKeyCode() != KeyEvent.KEYCODE_ENTER || key.getAction() != KeyEvent.ACTION_DOWN)) {
                return false;
            }
            String url = Address.resolve(v.getText().toString());
            if (!url.isEmpty()) navigate(url);
            return true;
        });
        address.setOnFocusChangeListener((v, focused) -> {
            if (!focused && active != null) address.setText(active.url);
        });
        findViewById(R.id.home).setOnClickListener(v -> {
            if (!active.url.isEmpty()) newTab("");
        });
        findViewById(R.id.search).setOnClickListener(v -> {
            address.requestFocus();
            getSystemService(InputMethodManager.class).showSoftInput(address, 0);
        });
        findViewById(R.id.reload).setOnClickListener(v -> {
            if (active.loading) active.session.stop();
            else active.session.reload();
        });
        findViewById(R.id.back).setOnClickListener(v -> active.session.goBack());
        findViewById(R.id.forward).setOnClickListener(v -> active.session.goForward());
        findViewById(R.id.add).setOnClickListener(v -> newTab(""));
        findViewById(R.id.tabs).setOnClickListener(v -> showTabs());
        findViewById(R.id.menu).setOnClickListener(v -> menu());
        shortcut(R.id.youtube, "https://m.youtube.com/");
        shortcut(R.id.telegram, "https://web.telegram.org/");
        shortcut(R.id.discord, "https://discord.com/app");
        shortcut(R.id.github, "https://github.com/");
        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(0, this::back);
        }
        if (state != null && state.getStringArrayList("urls") != null) {
            for (String url : state.getStringArrayList("urls")) tabs.add(new Tab(url));
            select(tabs.get(state.getInt("current")));
        } else {
            newTab(externalUrl(getIntent()));
        }
    }

    private String externalUrl(Intent intent) {
        String url = intent.getDataString();
        return Intent.ACTION_VIEW.equals(intent.getAction()) && Address.web(url) ? url : "";
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        String url = externalUrl(intent);
        if (!url.isEmpty()) newTab(url);
    }

    private void shortcut(int id, String url) {
        findViewById(id).setOnClickListener(v -> navigate(url));
    }

    private void hideKeyboard() {
        address.clearFocus();
        getSystemService(InputMethodManager.class).hideSoftInputFromWindow(address.getWindowToken(), 0);
    }

    private void navigate(String url) {
        hideKeyboard();
        // Keep the current origin visible until Gecko commits the new document.
        if (active.url.isEmpty()) active.url = url;
        if (!active.session.isOpen()) active.session.open(runtime);
        active.session.loadUri(url);
        update();
    }

    private void newTab(String url) {
        Tab tab = new Tab(url);
        tabs.add(tab);
        select(tab);
    }

    private void select(Tab tab) {
        hideKeyboard();
        if (active != null && active.session.isOpen()) active.session.setActive(false);
        view.releaseSession();
        active = tab;
        view.setSession(tab.session);
        if (!tab.url.isEmpty() && !tab.session.isOpen()) {
            tab.session.open(runtime);
            tab.session.loadUri(tab.url);
        }
        if (tab.session.isOpen()) tab.session.setActive(true);
        update();
    }

    private void close(Tab tab) {
        int index = tabs.indexOf(tab);
        if (index < 0) return;
        tabs.remove(index);
        if (tab == active) {
            if (tabs.isEmpty()) tabs.add(new Tab(""));
            select(tabs.get(Math.min(index, tabs.size() - 1)));
        }
        if (tab.session.isOpen()) tab.session.close();
        update();
    }

    private void update() {
        boolean home = active.url.isEmpty();
        if (!address.hasFocus() && !address.getText().toString().equals(active.url)) {
            address.setText(active.url);
            address.setSelection(0);
        }
        view.setVisibility(home ? View.GONE : View.VISIBLE);
        findViewById(R.id.start).setVisibility(home ? View.VISIBLE : View.GONE);
        findViewById(R.id.back).setEnabled(active.canBack);
        findViewById(R.id.forward).setEnabled(active.canForward);
        Button reload = findViewById(R.id.reload);
        reload.setEnabled(!home);
        reload.setText(active.loading ? "×" : "↻");
        reload.setContentDescription(active.loading ? "Остановить" : "Обновить");
        ((Button) findViewById(R.id.tabs)).setText(String.valueOf(tabs.size()));
        progress.setVisibility(active.loading ? View.VISIBLE : View.INVISIBLE);
        progress.setProgress(active.progress);
        int visibility = active.fullscreen ? View.GONE : View.VISIBLE;
        findViewById(R.id.top).setVisibility(visibility);
        findViewById(R.id.bottom).setVisibility(visibility);
    }

    private void back() {
        if (address.hasFocus()) hideKeyboard();
        else if (active.fullscreen) active.session.exitFullScreen();
        else if (active.canBack) active.session.goBack();
        else if (tabs.size() > 1) close(active);
        else if (!active.url.isEmpty()) close(active);
        else finish();
    }

    @Override public void onBackPressed() { back(); }

    private void showTabs() {
        LinearLayout list = new LinearLayout(this);
        list.setOrientation(LinearLayout.VERTICAL);
        ScrollView scroll = new ScrollView(this);
        scroll.addView(list);
        AlertDialog dialog = new AlertDialog.Builder(this).setTitle("Вкладки")
                .setView(scroll).setPositiveButton("Новая вкладка", (d, i) -> newTab("")).create();
        for (Tab tab : tabs) {
            LinearLayout row = new LinearLayout(this);
            Button name = new Button(this);
            name.setAllCaps(false);
            name.setMaxLines(2);
            name.setText(tab.title.isEmpty() ? (tab.url.isEmpty() ? "Новая вкладка" : tab.url) : tab.title);
            if (tab == active) name.setTextColor(Color.rgb(255,144,76));
            name.setOnClickListener(v -> { dialog.dismiss(); select(tab); });
            row.addView(name, new LinearLayout.LayoutParams(0, -2, 1));
            Button remove = new Button(this);
            remove.setText("×");
            remove.setContentDescription("Закрыть вкладку");
            remove.setOnClickListener(v -> { dialog.dismiss(); close(tab); });
            row.addView(remove);
            list.addView(row);
        }
        dialog.show();
    }

    private ArrayList<String> entries(String key) {
        ArrayList<String> items = new ArrayList<>();
        try {
            JSONArray array = new JSONArray(store.getString(key, "[]"));
            for (int i = 0; i < array.length(); i++) {
                String url = array.optString(i);
                if (Address.web(url)) items.add(url);
            }
        } catch (JSONException ignored) { /* Start with an empty list. */ }
        return items;
    }

    private void save(String key, String url, boolean remove) {
        ArrayList<String> items = entries(key);
        items.remove(url);
        if (!remove) items.add(0, url);
        if (key.equals("history") && items.size() > 100) items.remove(100);
        store.edit().putString(key, new JSONArray(items).toString()).apply();
    }

    private void library(String key, String title) {
        String[] urls = entries(key).toArray(new String[0]);
        AlertDialog.Builder dialog = new AlertDialog.Builder(this).setTitle(title);
        if (urls.length == 0) dialog.setMessage("Здесь пока пусто");
        else dialog.setItems(urls, (d, i) -> navigate(urls[i]));
        if (key.equals("history")) {
            dialog.setNeutralButton("Очистить список", (d, i) -> store.edit().remove(key).apply());
        }
        dialog.setNegativeButton("Закрыть", null).show();
    }

    private void menu() {
        String url = active.url;
        boolean saved = entries("bookmarks").contains(url);
        ArrayList<String> actions = new ArrayList<>(Arrays.asList("Закладки", "История", "Закрыть вкладку"));
        if (Address.web(url)) actions.add(saved ? "Удалить из закладок" : "Добавить в закладки");
        new AlertDialog.Builder(this).setTitle("LoweeFox")
                .setItems(actions.toArray(new String[0]), (d, i) -> {
                    switch (i) {
                        case 0 -> library("bookmarks", "Закладки");
                        case 1 -> library("history", "История");
                        case 2 -> close(active);
                        case 3 -> save("bookmarks", url, saved);
                    }
                }).show();
    }

    @Override protected void onSaveInstanceState(Bundle state) {
        super.onSaveInstanceState(state);
        ArrayList<String> urls = new ArrayList<>();
        for (Tab tab : tabs) urls.add(Address.web(tab.url) ? tab.url : "");
        state.putStringArrayList("urls", urls);
        state.putInt("current", tabs.indexOf(active));
    }

    @Override protected void onDestroy() {
        view.releaseSession();
        for (Tab tab : tabs) if (tab.session.isOpen()) tab.session.close();
        super.onDestroy();
    }

    private final class Tab implements GeckoSession.NavigationDelegate,
            GeckoSession.ProgressDelegate, GeckoSession.ContentDelegate {
        final GeckoSession session = new GeckoSession(new GeckoSessionSettings.Builder()
                .useTrackingProtection(true).build());
        String url, title = "";
        boolean canBack, canForward, loading, fullscreen;
        int progress;

        Tab(String url) {
            this.url = url;
            session.setNavigationDelegate(this);
            session.setProgressDelegate(this);
            session.setContentDelegate(this);
        }

        void refresh() { if (active == this) update(); }

        @Override public void onLocationChange(GeckoSession session, String location,
                List<GeckoSession.PermissionDelegate.ContentPermission> permissions, Boolean gesture) {
            if (location != null) url = location;
            refresh();
        }
        @Override public void onCanGoBack(GeckoSession s, boolean can) { canBack = can; refresh(); }
        @Override public void onCanGoForward(GeckoSession s, boolean can) { canForward = can; refresh(); }
        @Override public void onTitleChange(GeckoSession s, String value) { title = value == null ? "" : value; }
        @Override public void onPageStart(GeckoSession s, String uri) {
            loading = true;
            progress = 0;
            refresh();
        }
        @Override public void onProgressChange(GeckoSession s, int value) {
            progress = value;
            if (active == this) BrowserActivity.this.progress.setProgress(value);
        }
        @Override public void onPageStop(GeckoSession s, boolean success) {
            loading = false;
            if (success && Address.web(url)) save("history", url, false);
            refresh();
        }
        @Override public GeckoResult<String> onLoadError(GeckoSession s, String uri, WebRequestError error) {
            String message = switch (error.category) {
                case WebRequestError.ERROR_CATEGORY_SECURITY -> "Не удалось установить защищённое соединение.";
                case WebRequestError.ERROR_CATEGORY_SAFEBROWSING -> "Переход на опасный сайт заблокирован.";
                default -> "Проверьте адрес и подключение к интернету, затем обновите страницу.";
            };
            String html = "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'>"
                    + "<title>Страница недоступна</title><body style='background:#100f16;color:#fff9f3;"
                    + "font:18px sans-serif;padding:16vh 8vw'><h2 style='color:#ff904c'>"
                    + "Страница недоступна</h2>" + message;
            return GeckoResult.fromValue("data:text/html;charset=utf-8," + Uri.encode(html));
        }
        @Override public void onFullScreen(GeckoSession s, boolean value) {
            fullscreen = value;
            refresh();
        }
        @Override public GeckoResult<GeckoSession> onNewSession(GeckoSession s, String uri) {
            Tab tab = new Tab("");
            tabs.add(tab);
            select(tab);
            return GeckoResult.fromValue(tab.session);
        }
        @Override public void onCloseRequest(GeckoSession s) { close(this); }
        @Override public void onCrash(GeckoSession s) {
            if (active == this) Toast.makeText(BrowserActivity.this,
                    "Вкладка остановлена. Откройте страницу снова.", Toast.LENGTH_LONG).show();
            close(this);
        }
    }
}
