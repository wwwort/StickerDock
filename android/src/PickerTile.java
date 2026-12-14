package org.stickerdock.pocket;

import android.app.PendingIntent;
import android.content.Intent;
import android.os.Build;
import android.service.quicksettings.Tile;
import android.service.quicksettings.TileService;

public final class PickerTile extends TileService {
    @Override public void onStartListening() {
        Tile tile=getQsTile();
        if(tile!=null){
            tile.setState(Tile.STATE_INACTIVE);
            tile.setSubtitle("聊天选图");
            tile.updateTile();
        }
    }

    @Override public void onClick(){
        if(isLocked()) unlockAndRun(this::showPicker); else showPicker();
    }

    @SuppressWarnings("deprecation")
    private void showPicker(){
        Intent i=new Intent(this,SheetActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_CLEAR_TOP);
        if(Build.VERSION.SDK_INT>=34){
            startActivityAndCollapse(PendingIntent.getActivity(this,41,i,
                    PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT));
        } else startActivityAndCollapse(i);
    }
}
