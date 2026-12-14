package org.stickerdock.pocket;

import android.inputmethodservice.InputMethodService;
import android.content.ClipDescription;
import android.text.InputType;
import android.view.*;
import android.view.inputmethod.*;
import android.widget.FrameLayout;

public final class StickerKeyboard extends InputMethodService implements Panel.Host {
    private Panel panel;
    private boolean showing;
    private boolean sensitive=true;
    private String[] accepted;

    @Override public boolean onEvaluateFullscreenMode(){return false;}
    @Override public View onCreateInputView(){
        if(panel!=null)panel.release();
        panel=new Panel(this,this,"ime");
        FrameLayout holder=new FrameLayout(this);
        float d=getResources().getDisplayMetrics().density;
        int height=getResources().getConfiguration().screenHeightDp;
        int dp=Math.min(376,Math.max(202,(int)(height*(height<500?.58:.44))));
        holder.addView(panel.view,new FrameLayout.LayoutParams(-1,(int)(dp*d)));
        panel.view.setFocusable(false);
        panel.view.setFocusableInTouchMode(false);
        if(showing)refresh();
        return holder;
    }
    private static boolean privateField(EditorInfo e){
        if(e==null)return true;
        int kind=e.inputType&InputType.TYPE_MASK_CLASS;
        int v=e.inputType&InputType.TYPE_MASK_VARIATION;
        return kind==InputType.TYPE_CLASS_TEXT&&(v==InputType.TYPE_TEXT_VARIATION_PASSWORD||
               v==InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD||v==InputType.TYPE_TEXT_VARIATION_WEB_PASSWORD)
               ||kind==InputType.TYPE_CLASS_NUMBER&&v==InputType.TYPE_NUMBER_VARIATION_PASSWORD;
    }
    private void rememberTypes(EditorInfo info){
        sensitive=privateField(info);
        accepted=sensitive||info.contentMimeTypes==null?null:info.contentMimeTypes.clone();
    }
    private void refresh(){
        if(panel!=null)panel.show(accepted,sensitive);
    }
    @Override public void onStartInput(EditorInfo info,boolean restarting){
        super.onStartInput(info,restarting);
        rememberTypes(info);if(showing)refresh();
    }
    @Override public void onStartInputView(EditorInfo info,boolean restarting){
        super.onStartInputView(info,restarting);
        rememberTypes(info);showing=true;refresh();
    }
    @Override public void onFinishInputView(boolean finishing){
        showing=false;if(panel!=null)panel.hide();
        super.onFinishInputView(finishing);
    }
    @Override public void onFinishInput(){
        showing=false;sensitive=true;accepted=null;
        if(panel!=null)panel.hide();
        super.onFinishInput();
    }
    @Override public void onDestroy(){
        if(panel!=null)panel.release();super.onDestroy();
    }
    @Override public boolean active(){return showing;}
    @Override public boolean insert(String name,int session){
        if(!active()||sensitive||!Policy.canInsert(showing,panel.session,session,name,accepted))return false;
        InputConnection link=getCurrentInputConnection();
        if(link==null)return false;
        ClipDescription desc=new ClipDescription("StickerDock",new String[]{Policy.mime(name)});
        return link.commitContent(new InputContentInfo(StickerProvider.uri(name),desc,null),
            InputConnection.INPUT_CONTENT_GRANT_READ_URI_PERMISSION,null);
    }
    @Override public void afterAction(){if(active())previous();}
    @Override public void control(String op){
        if("switch".equals(op))previous();
        if("picker".equals(op))getSystemService(InputMethodManager.class).showInputMethodPicker();
        if("close".equals(op))requestHideSelf(0);
    }
    private void previous(){
        try{if(switchToPreviousInputMethod())return;}catch(RuntimeException ignored){}
        getSystemService(InputMethodManager.class).showInputMethodPicker();
    }
}
