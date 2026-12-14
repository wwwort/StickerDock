package org.stickerdock.pocket;

import java.util.regex.Pattern;

final class Policy {
    private static final Pattern NAME=Pattern.compile("BD-[0-9a-f]{12}(?:-hd\\.png|\\.(?:png|jpg|gif))");
    static boolean valid(String s){return s!=null && NAME.matcher(s).matches();}
    static String mime(String name){
        if(!valid(name))throw new IllegalArgumentException();
        return name.endsWith(".png")?"image/png":name.endsWith(".gif")?"image/gif":"image/jpeg";
    }
    static boolean accepts(String name,String[] types){
        if(!valid(name)||types==null)return false;
        for(String type:types)
            if(mime(name).equalsIgnoreCase(type)||"image/*".equalsIgnoreCase(type)||"*/*".equals(type))return true;
        return false;
    }
    static boolean canInsert(boolean live,int current,int requested,String name,String[] types){
        return live && current==requested && accepts(name,types);
    }
}
