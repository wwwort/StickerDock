package org.stickerdock.pocket;

import android.app.Activity;
import android.app.StatusBarManager;
import android.os.*;
import android.provider.Settings;
import android.content.*;
import android.graphics.drawable.Icon;
import android.view.*;
import android.view.inputmethod.InputMethodManager;

public class MainActivity extends Activity implements Panel.Host {
    private Panel panel;
    private boolean running,sheet;
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        sheet=this instanceof SheetActivity;
        panel=new Panel(this,this,sheet?"sheet":"home");
        setContentView(panel.view);
        if(Build.VERSION.SDK_INT>=30){
            getWindow().setDecorFitsSystemWindows(false);
            View content=findViewById(android.R.id.content);
            content.setOnApplyWindowInsetsListener((v,ins)->{
                android.graphics.Insets bars=ins.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout()|WindowInsets.Type.ime());
                v.setPadding(bars.left,bars.top,bars.right,bars.bottom);
                return WindowInsets.CONSUMED;
            });
            content.requestApplyInsets();
        }
    }
    @Override protected void onResume(){
        super.onResume();running=true;panel.show(null,false);
    }
    @Override protected void onPause(){running=false;panel.hide();super.onPause();}
    @Override protected void onDestroy(){panel.release();super.onDestroy();}
    @Override public void onBackPressed(){panel.back();}
    @Override public boolean active(){return running&&!isFinishing()&&!isDestroyed();}
    @Override public boolean insert(String name,int session){return false;}
    @Override public void afterAction(){if(sheet&&active())finish();}
    @Override public void control(String op){
        switch(op){
            case "close":finish();break;
            case "enable":startActivity(new Intent(Settings.ACTION_INPUT_METHOD_SETTINGS));break;
            case "switch":getSystemService(InputMethodManager.class).showInputMethodPicker();break;
            case "tile":
                if(Build.VERSION.SDK_INT<33){panel.note("下拉快捷面板，点编辑，添加「StickerDock 选图」");return;}
                getSystemService(StatusBarManager.class).requestAddTileService(
                    new ComponentName(this,PickerTile.class),"StickerDock 选图",
                    Icon.createWithResource(this,R.drawable.ic_tile),getMainExecutor(),r->{
                        if(!active())return;
                        panel.note(r==StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ADDED||
                            r==StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ALREADY_ADDED?
                            "已添加，下拉即可选图":"可在快捷面板的「编辑」中手动添加");
                    });
                break;
        }
    }
}
