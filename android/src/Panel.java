package org.stickerdock.pocket;

import android.content.*;
import android.graphics.Color;
import android.net.Uri;
import android.os.*;
import android.view.ViewGroup;
import android.webkit.*;
import android.widget.Toast;
import java.io.*;
import java.util.*;
import java.util.concurrent.*;
import org.json.JSONObject;

/** One offline, permissionless web surface for the keyboard, quick sheet and launcher. */
final class Panel {
    interface Host {
        boolean active();
        boolean insert(String name,int session);
        void afterAction();
        void control(String op);
    }
    private static final String SITE="https://pocket.invalid/";
    private static final ExecutorService IO=Executors.newSingleThreadExecutor();
    private final Handler main=new Handler(Looper.getMainLooper());
    private final Host host;
    private final Context app;
    private final SharedPreferences prefs;
    final WebView view;
    private final String mode;
    private boolean loaded,dead,blocked,busy,failed;
    private String[] types;
    int session;

    @SuppressWarnings("SetJavaScriptEnabled")
    Panel(Context c,Host h,String kind){
        host=h;mode=kind;app=c.getApplicationContext();
        prefs=app.getSharedPreferences("pocket",Context.MODE_PRIVATE);
        view=new WebView(c);
        view.setBackgroundColor("sheet".equals(mode)?Color.TRANSPARENT:Color.rgb(255,247,250));
        WebSettings settings=view.getSettings();
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setBlockNetworkLoads(true);
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        settings.setSupportMultipleWindows(false);
        settings.setSaveFormData(false);
        settings.setJavaScriptEnabled(true);
        settings.setTextZoom(100);
        view.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest req){return true;}
            @Override public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest req){
                return asset(req.getUrl());
            }
            @Override public void onPageFinished(WebView v,String url){
                if(dead||!url.equals(SITE+"index.html"))return;
                v.evaluateJavascript("typeof pocket==='object' && typeof pocket.open==='function'",ready->{
                    if(dead)return;
                    loaded="true".equals(ready);failed=!loaded;
                    sync();
                });
            }
        });
        view.addJavascriptInterface(new Bridge(),"Pocket");
        view.loadUrl(SITE+"index.html");
    }
    private WebResourceResponse asset(Uri uri){
        String url=uri.toString();
        if(url.startsWith(SITE)){
            String p=url.substring(SITE.length());
            String mime=null;
            if(p.equals("index.html"))mime="text/html";
            if(p.equals("app.css")||p.equals("packs.css"))mime="text/css";
            if(p.equals("packs.js"))mime="application/javascript";
            if(p.equals("logo.svg"))mime="image/svg+xml";
            if(p.equals("app.js")||p.equals("search.js")||p.equals("gallery.js"))mime="application/javascript";
            if(p.startsWith("media/")&&Policy.valid(p.substring(6)))mime=Policy.mime(p.substring(6));
            if(p.matches("thumb/BD-[0-9a-f]{12}\\.webp"))mime="image/webp";
            if(mime!=null)try{
                return new WebResourceResponse(mime,mime.startsWith("image/")?null:"UTF-8",app.getAssets().open(p));
            }catch(IOException ignored){}
        }
        return new WebResourceResponse("text/plain","UTF-8",404,"Unavailable",Collections.emptyMap(),new ByteArrayInputStream(new byte[0]));
    }
    private final class Bridge {
        @JavascriptInterface public String kind(){return mode;}
        @JavascriptInterface public String read(){return prefs.getString("local","{}");}
        @JavascriptInterface public String readPacks(){return prefs.getString("packs","[]");}
        @JavascriptInterface public boolean storePacks(String previous,String value){
            if(value==null||value.length()>2000000)return false;
            synchronized(Panel.class){
                if(!readPacks().equals(previous))return false;
                prefs.edit().putString("packs",value).apply();return true;
            }
        }
        @JavascriptInterface public String recents(){return prefs.getString("recents","");}
        @JavascriptInterface public void store(String value){
            if(value!=null&&value.length()<40000)prefs.edit().putString("local",value).apply();
        }
        @JavascriptInterface public void command(String op){
            main.post(()->{
                if(dead||!host.active())return;
                try{host.control(op);}catch(RuntimeException e){note("请在系统设置中手动操作");}
            });
        }
        @JavascriptInterface public void use(String op,String file,int n){
            main.post(()->perform(op,file,n));
        }
    }
    private void remember(String file){
        String id=file.substring(0,15);
        ArrayList<String> keys=new ArrayList<>(Arrays.asList(prefs.getString("recents","").split(",")));
        keys.remove("");keys.remove(id);keys.add(0,id);
        prefs.edit().putString("recents",String.join(",",keys.subList(0,Math.min(48,keys.size())))).apply();
    }
    private boolean current(int n){return !dead&&host.active()&&session==n&&!blocked;}
    private void perform(String op,String file,int n){
        if(!current(n)||busy||!Policy.valid(file))return;
        busy=true;
        try{
            if("save".equals(op)){
                IO.execute(()->{
                    boolean done=false;
                    try{Transfer.save(app,file);done=true;}catch(IOException|RuntimeException ignored){}
                    boolean ok=done;
                    main.post(()->complete(n,file,ok,"已存到相册 · 选最近的图片","保存失败，请检查可用空间或尝试复制",true));
                });
            }else if("copy".equals(op)){
                Transfer.copy(app,file);
                complete(n,file,true,"已复制 · 在聊天框长按粘贴","",true);
            }else if("insert".equals(op)&&"ime".equals(mode)){
                boolean ok=host.insert(file,n);
                complete(n,file,ok,"已交给当前应用","输入框未接收，请改用存相册或复制",true);
            }else if("share".equals(op)&&!"ime".equals(mode)){
                Transfer.share(view.getContext(),file);
                complete(n,file,true,"已打开系统分享","",false);
            }else complete(n,file,false,"","该操作不可用",false);
        }catch(RuntimeException e){
            complete(n,file,false,"","操作未完成，请尝试存相册",false);
        }
    }
    private void complete(int n,String file,boolean ok,String yes,String no,boolean returnToChat){
        busy=false;
        if(ok)remember(file);
        if(!current(n))return;
        String msg=ok?yes:no;
        run("pocket.finish("+ok+","+JSONObject.quote(msg)+")");
        if(ok&&returnToChat&&!"home".equals(mode)){
            Toast.makeText(app,msg,Toast.LENGTH_SHORT).show();
            try{host.afterAction();}catch(RuntimeException ignored){}
        }
    }
    void show(String[] allowed,boolean password){
        ++session;types=allowed;blocked=password;view.onResume();sync();
    }
    private void sync(){
        if(dead||!host.active())return;
        if(failed){
            Toast.makeText(app,"无法显示本地图库，请更新系统 WebView 后重试",Toast.LENGTH_LONG).show();
            if("ime".equals(mode))host.control("picker");
            return;
        }
        if(!loaded)return;
        StringBuilder valid=new StringBuilder();
        for(String ext:new String[]{"png","jpg","gif"})
            if(Policy.accepts("BD-000000000000."+ext,types))valid.append(ext).append(',');
        run("pocket.open("+session+",'"+valid+"',"+blocked+")");
    }
    void hide(){
        ++session;
        if("ime".equals(mode))run("pocket.hide()");
        view.onPause();
    }
    void back(){
        if(!loaded){host.control("close");return;}
        view.evaluateJavascript("pocket.back()",v->{if(!dead&&"false".equals(v))host.control("close");});
    }
    void note(String s){run("pocket.note("+JSONObject.quote(s)+")");}
    private void run(String js){if(loaded&&!dead)view.evaluateJavascript(js,null);}
    void release(){
        dead=true;
        if(view.getParent() instanceof ViewGroup)((ViewGroup)view.getParent()).removeView(view);
        view.removeJavascriptInterface("Pocket");view.destroy();
    }
}
