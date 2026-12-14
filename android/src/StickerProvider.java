package org.stickerdock.pocket;

import android.content.*;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;
import java.io.*;

/** Only bundled media can be shared. The recipient gets read access to one URI. */
public final class StickerProvider extends ContentProvider {
    private static final String AUTH="org.stickerdock.pocket.stickers";
    static Uri uri(String name){
        if(!Policy.valid(name))throw new IllegalArgumentException();
        return new Uri.Builder().scheme("content").authority(AUTH).appendPath(name).build();
    }
    private static String filename(Uri uri){
        String s=uri.getLastPathSegment();
        if(!Policy.valid(s)||!uri.equals(uri(s)))throw new IllegalArgumentException();
        return s;
    }
    @Override public boolean onCreate(){return true;}
    @Override public String getType(Uri uri){return Policy.mime(filename(uri));}
    @Override public Cursor query(Uri uri,String[] columns,String selection,String[] args,String sort){
        String name=filename(uri);
        if(columns==null)columns=new String[]{OpenableColumns.DISPLAY_NAME,OpenableColumns.SIZE};
        MatrixCursor out=new MatrixCursor(columns);
        try(android.content.res.AssetFileDescriptor fd=getContext().getAssets().openFd("media/"+name)){
            MatrixCursor.RowBuilder row=out.newRow();
            for(String key:columns){
                if(OpenableColumns.DISPLAY_NAME.equals(key))row.add(name);
                else if(OpenableColumns.SIZE.equals(key))row.add(fd.getLength());
                else row.add(null);
            }
        }catch(IOException ignored){}
        return out;
    }
    static void stream(Context c,String name,OutputStream dst)throws IOException{
        if(!Policy.valid(name))throw new FileNotFoundException();
        try(InputStream src=c.getAssets().open("media/"+name)){
            byte[] b=new byte[65536];
            for(int n;(n=src.read(b))!=-1;)dst.write(b,0,n);
        }
    }
    @Override public synchronized ParcelFileDescriptor openFile(Uri uri,String mode)throws FileNotFoundException{
        if(!"r".equals(mode))throw new FileNotFoundException("Read only");
        String name=filename(uri);
        Context c=getContext();
        File file=new File(c.getCacheDir(),"v1-"+name);
        if(!file.isFile()){
            File tmp=new File(c.getCacheDir(),"v1-"+name+".part");
            try{
                try(FileOutputStream dest=new FileOutputStream(tmp)){stream(c,name,dest);}
                if(!tmp.renameTo(file))throw new IOException();
            }catch(IOException e){tmp.delete();throw new FileNotFoundException(name);}
        }
        return ParcelFileDescriptor.open(file,ParcelFileDescriptor.MODE_READ_ONLY);
    }
    @Override public Uri insert(Uri u,ContentValues v){throw new UnsupportedOperationException();}
    @Override public int update(Uri u,ContentValues v,String q,String[] args){throw new UnsupportedOperationException();}
    @Override public int delete(Uri u,String q,String[] args){throw new UnsupportedOperationException();}
}
