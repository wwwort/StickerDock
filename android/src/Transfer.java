package org.stickerdock.pocket;

import android.content.*;
import android.net.Uri;
import android.provider.MediaStore;
import android.provider.MediaStore.Images.Media;
import java.io.*;

final class Transfer {
    static void save(Context c,String name)throws IOException{
        ContentValues fields=new ContentValues();
        fields.put(Media.DISPLAY_NAME,"StickerDock-"+System.currentTimeMillis()+"-"+name);
        fields.put(Media.RELATIVE_PATH,"Pictures/StickerDock");
        fields.put(Media.MIME_TYPE,Policy.mime(name));
        fields.put(Media.DATE_TAKEN,System.currentTimeMillis());
        fields.put(Media.IS_PENDING,1);
        ContentResolver res=c.getContentResolver();
        Uri item=res.insert(Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY),fields);
        if(item==null)throw new IOException();
        boolean complete=false;
        try{
            try(OutputStream out=res.openOutputStream(item,"w")){
                if(out==null)throw new IOException();
                StickerProvider.stream(c,name,out);
            }
            fields.clear();
            fields.put(Media.IS_PENDING,0);
            if(res.update(item,fields,null,null)!=1)throw new IOException();
            complete=true;
        }finally{
            if(!complete)res.delete(item,null,null);
        }
    }
    static void copy(Context c,String name){
        Uri uri=StickerProvider.uri(name);
        ClipData data=new ClipData("StickerDock",new String[]{Policy.mime(name)},new ClipData.Item(uri));
        c.getSystemService(ClipboardManager.class).setPrimaryClip(data);
    }
    static void share(Context c,String name){
        Uri uri=StickerProvider.uri(name);
        Intent share=new Intent(Intent.ACTION_SEND).setType(Policy.mime(name))
                .putExtra(Intent.EXTRA_STREAM,uri).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        share.setClipData(new ClipData("StickerDock",new String[]{Policy.mime(name)},new ClipData.Item(uri)));
        c.startActivity(Intent.createChooser(share,"分享这张表情"));
    }
}
