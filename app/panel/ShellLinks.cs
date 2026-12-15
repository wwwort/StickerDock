using System;
using System.IO;
using System.Windows.Forms;
using System.Runtime.InteropServices;

// One per-user shell link per destination. A matching filename alone is never ownership.
internal sealed class ShellLinks {
    readonly string root,title,target,prefix;
    readonly string[] paths;
    static readonly string[] labels={"登录时自动启动","桌面快捷方式","开始菜单快捷方式"};
    internal ShellLinks(string dir,string name,string python){
        root=dir;title=name;
        string exe=Path.Combine(dir,name+".exe");
        if(python==null && File.Exists(exe)){
            target=exe;prefix="";
        }else{
            target=python??Environment.GetEnvironmentVariable("STICKER_PYTHONW");
            if(String.IsNullOrWhiteSpace(target))target=Path.Combine(dir,@".venv\Scripts\pythonw.exe");
            prefix="-X utf8 \""+Path.Combine(dir,@"app\quickstart.pyw")+"\"";
        }
        paths=new string[3];
        var folders=new[]{Environment.SpecialFolder.Startup,Environment.SpecialFolder.DesktopDirectory,Environment.SpecialFolder.Programs};
        for(int i=0;i<3;i++){
#if LINK_TEST
            string folder=Path.Combine(root,"test-shell",folders[i].ToString());
#else
            string folder=Environment.GetFolderPath(folders[i]);
#endif
            if(!String.IsNullOrWhiteSpace(folder))paths[i]=Path.Combine(folder,title+".lnk");
        }
    }
    string Args(int i){return (prefix+(i==0?" --tray":"")).Trim();}
    // 0 absent, 1 owned by this installation, 2 unrelated or unavailable.
    int Check(int i,string path,bool create){
        if(path==null)return 2;
        if(!create&&!File.Exists(path))return 0;
        if(!create&&(File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)return 2;
        dynamic shell=null,link=null;
        try{
            shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell",true));
            link=shell.CreateShortcut(path);
            if(create){
                link.TargetPath=target;link.Arguments=Args(i);link.WorkingDirectory=root;
                link.IconLocation=Application.ExecutablePath+",0";
                link.Description=title+(i==0?" · 登录后驻留托盘":" · 快速选图");
                link.Save();return 1;
            }
            return String.Equals((string)link.TargetPath,target,StringComparison.OrdinalIgnoreCase)
                &&String.Equals((string)link.Arguments,Args(i),StringComparison.OrdinalIgnoreCase)?1:2;
        }finally{
            if(link!=null)Marshal.FinalReleaseComObject((object)link);
            if(shell!=null)Marshal.FinalReleaseComObject((object)shell);
        }
    }
    int State(int i){return Check(i,paths[i],false);}
    internal void Set(int i,bool enable){
        var path=paths[i];int state=State(i);
        if(!enable){if(state==1)File.Delete(path);return;}
        if(state==1)return;
        if(state==2)throw new IOException("该位置已有其他同名快捷方式或不可用，请先检查。");
        if(!File.Exists(target))throw new FileNotFoundException("找不到启动程序",target);
        string folder=Path.GetDirectoryName(path);
        Directory.CreateDirectory(folder);
        string tmp=Path.Combine(folder,"."+Guid.NewGuid().ToString("N")+".lnk");
        try{
            Check(i,tmp,true);
            if(Check(i,tmp,false)!=1)throw new IOException("快捷方式验证失败。");
            File.Move(tmp,path);
        }finally{if(File.Exists(tmp))File.Delete(tmp);}
    }
    internal void AddTo(ContextMenuStrip menu,Action<string> notify){
        var items=new ToolStripMenuItem[3];
        for(int j=0;j<3;j++){
            int i=j;
            items[i]=new ToolStripMenuItem(labels[i],null,delegate{
                try{
                    bool enable=State(i)!=1;Set(i,enable);
                    notify(labels[i]+(enable?"已开启":"已关闭"));
                }catch(Exception e){MessageBox.Show(e.Message,title,MessageBoxButtons.OK,MessageBoxIcon.Warning);}
            });
            menu.Items.Add(items[i]);
        }
        menu.Opening+=delegate{
            for(int i=0;i<3;i++){
                try{items[i].Checked=State(i)==1;}
                catch{items[i].Checked=false;}
            }
        };
    }
    internal int Run(string[] args,string[] keys){
        try{
            if(args.Length==1&&args[0]=="--link-state"){
                int result=0;for(int i=0;i<3;i++)if(State(i)==1)result|=1<<i;
                return result;
            }
            if(args.Length==2&&args[0]=="--startup"&&(args[1]=="on"||args[1]=="off")){
                Set(0,args[1]=="on");return 0;
            }
            int mask,key;
            if(args.Length!=3||args[0]!="--set-links"||!int.TryParse(args[1],out mask)||mask<0||mask>7||
                !int.TryParse(args[2],out key)||key<0||key>keys.Length)return 16;
            int errors=0;
            for(int i=0;i<3;i++){
                try{Set(i,(mask&(1<<i))!=0);}catch{errors|=1<<i;}
            }
            if(key>0){
                var user=Directory.CreateDirectory(Path.Combine(root,"user"));
                File.WriteAllText(Path.Combine(user.FullName,"hotkey.txt"),keys[key-1]);
            }
            return errors;
        }catch{return 16;}
    }
}
