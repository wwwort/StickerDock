package org.stickerdock.pocket;

public class CheckPolicy {
    public static void main(String[] args){
        String key="BD-fd3ae0e1b905";
        String[] types={"image/png"};
        for(String name:new String[]{key+".png",key+"-hd.png",key+".jpg",key+".gif"}){
            assert Policy.valid(name);
            assert Policy.accepts(name,new String[]{"image/*"});
            assert Policy.accepts(name,new String[]{"*/*"});
            assert !Policy.accepts(name,null);
            assert !Policy.accepts(name,new String[]{"text/plain"});
            assert !Policy.canInsert(false,1,1,name,types);
            assert !Policy.canInsert(true,2,1,name,types);
            assert Policy.canInsert(true,1,1,name,types)==name.endsWith(".png");
        }
        for(String name:new String[]{null,"",key+"-hd.gif","../"+key+".png",key+".jpg?a",key+".png/other","marks.json",key+".png\n"})
            assert !Policy.valid(name);
        System.out.println("File whitelist and MIME, session, focus guards OK");
    }
}
