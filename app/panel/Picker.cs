// .NET Framework x64. The user selects an image. No chat APIs or message history.
using System;
using System.IO;
using System.Drawing;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Forms;
using UIA=System.Windows.Automation;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

sealed class Picker : Form
{
    [DllImport("user32.dll")] static extern bool RegisterHotKey(IntPtr hwnd,int id,uint mods,uint vk);
    [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr hwnd,int id);
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr hwnd);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern bool IsWindow(IntPtr hwnd);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr hwnd);
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr hwnd,out WindowBox rect);
    [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr hwnd);
    [DllImport("user32.dll")] static extern IntPtr WindowFromPoint(Point pt);
    [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr hwnd,uint flag);
    [StructLayout(LayoutKind.Sequential)] struct WindowBox{public int left,top,right,bottom;}
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd,out int pid);
    [DllImport("user32.dll")] static extern bool GetGUIThreadInfo(uint id,ref GuiThread info);
    [StructLayout(LayoutKind.Sequential)]
    struct GuiThread {
        public int size,flags;
        public IntPtr active,focus,capture,menu,move,caret;
        public int left,top,right,bottom;
    }
    [DllImport("user32.dll")] static extern short GetAsyncKeyState(int code);
    [DllImport("user32.dll")] static extern uint GetClipboardSequenceNumber();
    [DllImport("user32.dll")] static extern bool ReleaseCapture();
    [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr h,int m,IntPtr w,IntPtr l);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern IntPtr FindWindow(string cls,string title);
    [DllImport("user32.dll")] static extern bool PostMessage(IntPtr h,int m,IntPtr w,IntPtr l);
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] static extern uint SendInput(uint n,Input[] events,int size);
    [StructLayout(LayoutKind.Explicit,Size=40)]
    struct Input {
        [FieldOffset(0)]public uint type;
        [FieldOffset(8)]public ushort vk;
        [FieldOffset(12)]public uint flags;
        public Input(ushort key,bool up){type=1;vk=key;flags=up?2u:0u;}
    }
    const int Wake=0x8000+211,HotKey=0x312,KeyId=3703;
    static readonly string Root=Path.GetFullPath(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,@"..\.."));
    readonly WebView2 web=new WebView2();
    readonly string url;
    readonly bool probe;
    bool silent;
    readonly Process owner;
    NotifyIcon tray;
    IntPtr target,targetFocus;
    int targetPid;
    string hot="托盘双击",client="";
    string route="chat";
    static readonly string[] Shortcuts={"Alt + Q","F8","Alt + X","Alt + B","Ctrl + Alt + B"};
    static readonly uint[] Modifiers={1,0,1,1,3},VirtualKeys={0x51,0x77,0x58,0x42,0x42};
    readonly ToolStripMenuItem[] choices=new ToolStripMenuItem[Shortcuts.Length];
    int registered=-1;
    bool ready=false,exiting=false,dragging=false,autoPaste=true;
    string probeAction="";
    long activation=0;
    int scale(int n){using(Graphics g=CreateGraphics())return (int)Math.Round(n*g.DpiX/96);}
    static string TitleFor(int pid){return "StickerDock · 聊天选图 "+pid;}
    static int Pid(IntPtr w){
        if(w==IntPtr.Zero||!IsWindow(w))return 0;
        int pid;GetWindowThreadProcessId(w,out pid);return pid;
    }
    static IntPtr FocusIn(IntPtr w){
        int pid;
        uint thread=GetWindowThreadProcessId(w,out pid);
        var info=new GuiThread{size=Marshal.SizeOf(typeof(GuiThread))};
        if(thread==0||!GetGUIThreadInfo(thread,ref info)||info.active!=w||info.menu!=IntPtr.Zero||info.move!=IntPtr.Zero)
            return IntPtr.Zero;
        return info.focus;
    }
    static string Client(int pid){
        if(pid==0)return "";
        try{using(var p=Process.GetProcessById(pid)){
            switch(p.ProcessName.ToLowerInvariant()){
                case "qq":return "QQ";
                case "tim":return "TIM";
                case "wechat":case "weixin":return "微信";
            }
        }}catch{}
        return "";
    }
    // Query only the fixed device-transfer header in the QQ window. Never request
    // the editor value, conversation title, message list or a contact identity.
    static readonly bool DesktopCheck=Array.IndexOf(Environment.GetCommandLineArgs(),"--test-taskbar")>=0;
    static void CheckNote(string text){
        if(DesktopCheck)try{File.AppendAllText(Path.Combine(Root,"work","qq-route.log"),text+Environment.NewLine);}catch{}
    }
    static string QQRoute(IntPtr window){
        var sw=Stopwatch.StartNew();
        try{
            WindowBox r;
            if(!GetWindowRect(window,out r))return "unknown";
            var bounds=new System.Windows.Rect(r.left,r.top,r.right-r.left,r.bottom-r.top);
            double dpi=GetDpiForWindow(window)/96.0;
            int inset=(int)Math.Round(66*Math.Max(1,dpi));
            var p=new Point(r.right-inset,r.top+inset);
            if(GetAncestor(WindowFromPoint(p),2)!=window)return "unknown";
            var item=UIA.AutomationElement.FromPoint(new System.Windows.Point(p.X,p.Y));
            if(item==null)return "unknown";
            var b=item.Current.BoundingRectangle;
            CheckNote("anchor "+item.Current.ControlType.ProgrammaticName+" box "+(int)b.Width+"x"+(int)b.Height+" "+sw.ElapsedMilliseconds+"ms");
            var match=new UIA.PropertyCondition(UIA.AutomationElement.NameProperty,"导入手机相册");
            if(item.FindFirst(UIA.TreeScope.Element,match)!=null&&HeaderMatches(bounds,b))return "phone";
            if(b.Height<=110*dpi&&b.Width<=260*dpi&&item.FindFirst(UIA.TreeScope.Children,match)!=null&&HeaderMatches(bounds,b))return "phone";
            return "chat";
        }catch(Exception ex){CheckNote(ex.GetType().Name);return "unknown";}
        finally{CheckNote("finish "+sw.ElapsedMilliseconds+"ms");}
    }
    static bool HeaderMatches(System.Windows.Rect bounds,System.Windows.Rect b){
        return !b.IsEmpty&&!bounds.IsEmpty&&b.Width>0&&b.Height>0&&bounds.IntersectsWith(b)
            &&b.Top-bounds.Top<Math.Max(100,7*b.Height)&&bounds.Right-b.Right<Math.Max(90,5*b.Height);
    }
    static bool CanInsert(string app,string mode){
        return app=="微信"||app=="TIM"||(app=="QQ"&&mode=="chat");
    }
    static bool KeysReleased(){
        foreach(var k in new[]{0x0D,0x10,0x11,0x12,0x56,0x5B,0x5C,0x01})
            if((GetAsyncKeyState(k)&0x8000)!=0)return false;
        return true;
    }
    static bool MayPaste(bool active,bool sameWindow,bool sameOwner,bool eligible,bool unchanged,bool released,bool sameFocus){
        return active&&sameWindow&&sameOwner&&eligible&&unchanged&&released&&sameFocus;
    }
    static string LocalFile(string id,string relative){
        if(!Regex.IsMatch(id,@"\ABD-[0-9a-f]{12}\z")||
          (relative!="hd/"+id+".png"&&!Regex.IsMatch(relative,@"\A(?:originals|compat|user)/"+Regex.Escape(id)+@"\.(?:png|jpg|gif|webp)\z")))return null;
        var file=Path.GetFullPath(Path.Combine(Root,relative));
        if(!File.Exists(file)||(File.GetAttributes(file)&FileAttributes.ReparsePoint)!=0)return null;
        if((File.GetAttributes(Path.GetDirectoryName(file))&FileAttributes.ReparsePoint)!=0)return null;
        return file;
    }
    Picker(string home,Process parent,bool test,bool background){
        url=home;probe=test;owner=parent;silent=background;
        Text=TitleFor(owner.Id);ShowInTaskbar=!probe&&DesktopCheck;
        StartPosition=FormStartPosition.Manual;FormBorderStyle=FormBorderStyle.None;
        BackColor=Color.FromArgb(248,248,252);
        TopMost=!probe;KeyPreview=true;AutoScaleMode=AutoScaleMode.None;
        if(probe||silent){Opacity=0;Location=new Point(-12000,-12000);}
        Controls.Add(web);web.Dock=DockStyle.Fill;web.AllowExternalDrop=false;
        owner.EnableRaisingEvents=true;
        owner.Exited+=delegate{try{BeginInvoke(new Action(Quit));}catch{}};
        FormClosed+=delegate{
            if(registered>=0)UnregisterHotKey(Handle,KeyId+registered);
            if(tray!=null){tray.Visible=false;tray.Dispose();}
            owner.Dispose();
        };
    }
    protected override bool ShowWithoutActivation{get{return probe||silent;}}
    protected override CreateParams CreateParams{
        get{var c=base.CreateParams;c.ClassStyle|=0x20000;return c;}
    }
    protected override void OnFormClosing(FormClosingEventArgs e){
        if(!exiting&&e.CloseReason==CloseReason.UserClosing){Hide();e.Cancel=true;return;}
        base.OnFormClosing(e);
    }
    void Quit(){exiting=true;Close();}
    void Notify(string msg){
        if(tray!=null)tray.ShowBalloonTip(2400,"StickerDock · 聊天选图",msg,ToolTipIcon.Info);
    }
    string Preference(string file,string value){
        var path=Path.Combine(Root,"user",file);
        if(probe)return "";
        try{
            if(value==null)return File.Exists(path)?File.ReadAllText(path).Trim():"";
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            File.WriteAllText(path,value);
        }catch{Notify("偏好保存失败，当前选项仅在本次运行生效。");}
        return "";
    }
    void WriteReady(){
        if(!ready||probe)return;
        File.WriteAllText(Path.Combine(Root,"work","panel-ready.txt"),
            Process.GetCurrentProcess().Id+"|"+owner.Id+"|"+hot+"|"+url);
    }
    bool SwitchShortcut(int i,bool remember){
        if(i<0||i>=Shortcuts.Length)return false;
        if(i!=registered){
            if(!RegisterHotKey(Handle,KeyId+i,0x4000u|Modifiers[i],VirtualKeys[i])){
                if(remember)Notify(Shortcuts[i]+" 已被占用，仍使用 "+hot+"。");
                return false;
            }
            if(registered>=0)UnregisterHotKey(Handle,KeyId+registered);
            registered=i;hot=Shortcuts[i];
        }
        if(remember)Preference("hotkey.txt",hot);
        if(tray!=null){
            tray.Text="StickerDock · 聊天选图   "+hot;
            tray.ContextMenuStrip.Items[0].Text="快速选图   "+hot;
            for(int j=0;j<choices.Length;j++)choices[j].Checked=j==i;
            if(ready)web.CoreWebView2.PostWebMessageAsString("key||"+hot);
            WriteReady();
        }
        return true;
    }
    void Position(bool center){
        var rect=Screen.FromPoint(Cursor.Position).WorkingArea;
        var width=Math.Min(scale(554),rect.Width-12);
        var height=Math.Min(scale(660),rect.Height-12);
        if(probe||silent){Size=new Size(scale(554),scale(660));return;}
        var point=center?new Point(rect.Left+(rect.Width-width)/2,rect.Top+(rect.Height-height)/2):
            new Point(Cursor.Position.X-width/2,Cursor.Position.Y-height+36);
        Bounds=new Rectangle(Math.Max(rect.Left+5,Math.Min(rect.Right-width-5,point.X)),
            Math.Max(rect.Top+5,Math.Min(rect.Bottom-height-5,point.Y)),width,height);
    }
    void FocusSearch(){
        if(!ready||!Visible)return;
        if(!probe)web.Focus();
        web.CoreWebView2.PostWebMessageAsString("show|"+client+"|"+hot+"|"+activation+"|"+(autoPaste?"on":"off")+"|"+route);
    }
    void ForgetTarget(){
        ++activation;
        target=targetFocus=IntPtr.Zero;targetPid=0;client="";route="chat";
    }
    protected override void OnDeactivate(EventArgs e){
        base.OnDeactivate(e);
        if(probe||exiting||target==IntPtr.Zero)return;
        ForgetTarget();
        if(ready)web.CoreWebView2.PostWebMessageAsString("lost|||"+activation);
    }
    async void OpenPicker(bool fromKey){
        if(probe)return;
        silent=false;Opacity=1;
        var w=GetForegroundWindow();
        if(w==Handle&&Visible){
            if(fromKey)ReturnToChat(false,0,"");else FocusSearch();
            return;
        }
        ForgetTarget();
        target=fromKey?w:IntPtr.Zero;targetPid=Pid(target);client=Client(targetPid);
        if(client!=""){
            targetFocus=FocusIn(target);
            if(targetFocus==IntPtr.Zero)client="";
        }
        Task<string> check=null;
        long serial=activation;
        if(client=="QQ"){
            route="checking";
            check=Task.Run(()=>QQRoute(w));
            await Task.WhenAny(check,Task.Delay(140));
            if(exiting||activation!=serial)return;
            if(GetForegroundWindow()!=w||Pid(w)!=targetPid){ForgetTarget();return;}
            if(check.IsCompleted)route=check.Result;
        }
        Position(!fromKey);
        Show();Activate();SetForegroundWindow(Handle);FocusSearch();
        if(check!=null&&route=="checking"){
            var done=await Task.WhenAny(check,Task.Delay(1800));
            if(exiting||activation!=serial||target!=w||client!="QQ"||!Visible)return;
            route=done==check?check.Result:"unknown";
            if(ready)web.CoreWebView2.PostWebMessageAsString("route|"+serial+"|"+route);
        }
    }
    void Library(){
        Hide();
        Process.Start(new ProcessStartInfo(url){UseShellExecute=true});
    }
    static ShellLinks DesktopLinks(){
        return new ShellLinks(Root,"StickerDock",Environment.GetEnvironmentVariable("STICKER_PYTHONW"));
    }
    void InstallTray(){
        var menu=new ContextMenuStrip();
        menu.Items.Add("快速选图   "+hot,null,delegate{OpenPicker(false);});
        var shortcuts=new ToolStripMenuItem("呼出快捷键");
        for(int j=0;j<choices.Length;j++){
            int i=j;
            choices[i]=new ToolStripMenuItem(Shortcuts[i],null,delegate{SwitchShortcut(i,true);});
            choices[i].Checked=i==registered;
            shortcuts.DropDownItems.Add(choices[i]);
        }
        menu.Items.Add(shortcuts);
        menu.Items.Add(new ToolStripSeparator());
        DesktopLinks().AddTo(menu,Notify);
        menu.Items.Add(new ToolStripSeparator());
        menu.Items.Add("打开完整图库",null,delegate{Library();});
        menu.Items.Add(new ToolStripSeparator());
        menu.Items.Add("退出聊天助手",null,delegate{Quit();});
        tray=new NotifyIcon{Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath),
            Text="StickerDock · 聊天选图   "+hot,ContextMenuStrip=menu,Visible=true};
        tray.DoubleClick+=delegate{OpenPicker(false);};
    }
    protected override void WndProc(ref Message m){
        if(!probe&&(m.Msg==Wake||(m.Msg==HotKey&&registered>=0&&m.WParam.ToInt32()==KeyId+registered))){
            if(!dragging)OpenPicker(m.Msg==HotKey);return;
        }
        base.WndProc(ref m);
    }
    protected override void OnLoad(EventArgs e){
        base.OnLoad(e);
        Position(true);
        autoPaste=Preference("auto-paste.txt",null)!="off";
        int preferred=Array.IndexOf(Shortcuts,Preference("hotkey.txt",null));
        if(!SwitchShortcut(preferred,false))
            foreach(int i in new[]{0,2,3,4})if(SwitchShortcut(i,false))break;
        if(!probe)InstallTray();
    }
    protected override async void OnShown(EventArgs e){
        base.OnShown(e);
        try{
            if(owner.HasExited){Quit();return;}
            string profile=Path.Combine(Root,"work",probe?"test-webview":"chat-webview");
            var opts=new CoreWebView2EnvironmentOptions("--disable-background-networking --disable-component-update --no-first-run --disable-sync --disable-breakpad");
            var env=await CoreWebView2Environment.CreateAsync(null,profile,opts);
            await web.EnsureCoreWebView2Async(env);
            var core=web.CoreWebView2;
            core.Settings.AreDefaultContextMenusEnabled=false;
            core.Settings.AreDevToolsEnabled=false;
            core.Settings.AreHostObjectsAllowed=false;
            core.Settings.AreDefaultScriptDialogsEnabled=false;
            core.Settings.IsStatusBarEnabled=false;
            core.Settings.IsZoomControlEnabled=false;
            core.Settings.AreBrowserAcceleratorKeysEnabled=false;
            core.Settings.IsWebMessageEnabled=true;
            core.NavigationStarting+=(s,a)=>{a.Cancel=a.Uri!=url+"panel.html";};
            core.NewWindowRequested+=(s,a)=>a.Handled=true;
            core.PermissionRequested+=(s,a)=>a.State=CoreWebView2PermissionState.Deny;
            core.AddWebResourceRequestedFilter("*",CoreWebView2WebResourceContext.All);
            core.WebResourceRequested+=(s,a)=>{
                if(!a.Request.Uri.StartsWith(url,StringComparison.Ordinal))
                    a.Response=env.CreateWebResourceResponse(null,403,"Offline","");
            };
            core.WebMessageReceived+=MessageFromPanel;
            core.Navigate(url+"panel.html");
            await Task.Delay(12000);
            if(!ready&&!exiting)Fail(new Exception("本机图库未响应，请重新启动聊天助手。"));
        }catch(Exception err){Fail(err);}
    }
    async void ReturnToChat(bool paste,uint clip,string kind){
        if(probe||!Visible)return;
        var w=target;var focus=targetFocus;var pid=targetPid;var name=client;
        bool insert=CanInsert(name,route);
        bool active=GetForegroundWindow()==Handle;
        bool known=active&&pid!=0&&pid==Pid(w)&&!IsIconic(w);
        ForgetTarget();
        long current=activation;
        if(!active){if(kind!="")Notify("已复制，窗口已切换，请手动粘贴。");return;}
        if(known)SetForegroundWindow(w);
        Hide();
        if(kind=="credit"||kind=="gif-credit")Notify("请查看这张图片的署名说明");
        if(!paste||!autoPaste||!insert||(kind!="image"&&kind!="gif"&&kind!="gif-credit"))return;
        for(int attempt=0;known&&attempt<16;attempt++){
            await Task.Delay(attempt==0?65:30);
            if(exiting||current!=activation||Visible)return;
            if(GetForegroundWindow()!=w||pid!=Pid(w)||IsIconic(w)||clip==0||clip!=GetClipboardSequenceNumber())break;
            if(!KeysReleased())continue;
            var now=FocusIn(w);
            if(now==IntPtr.Zero)continue;
            if(!MayPaste(active,GetForegroundWindow()==w,pid==Pid(w),name==Client(pid),
                clip==GetClipboardSequenceNumber(),KeysReleased(),focus==now))break;
            Input[] keys={new Input(17,false),new Input(86,false),new Input(86,true),new Input(17,true)};
            if(GetForegroundWindow()==w&&SendInput(4,keys,Marshal.SizeOf(typeof(Input)))==4)return;
            break;
        }
        Notify("未能确认原输入窗口或剪贴板，请检查后手动粘贴。");
    }
    void MessageFromPanel(object sender,CoreWebView2WebMessageReceivedEventArgs e){
        if(e.Source!=url+"panel.html")return;
        string msg;try{msg=e.TryGetWebMessageAsString();}catch{return;}
        if(msg=="ready"){
            ready=true;
            if(!probe){
                if(silent){Hide();silent=false;Opacity=1;}
                WriteReady();
            }
            FocusSearch();
            if(probe)RunProbe();
            return;
        }
        if(probe){
            if(msg.StartsWith("paste|")||msg.StartsWith("copy|"))probeAction=msg;
            return;
        }
        if(!Visible||exiting)return;
        if(msg=="hide"){ReturnToChat(false,0,"");return;}
        if(msg=="library"){Library();return;}
        if(msg=="move"){
            BeginInvoke(new Action(delegate{ReleaseCapture();SendMessage(Handle,0xa1,(IntPtr)2,IntPtr.Zero);}));return;
        }
        var a=msg.Split('|');
        if(a.Length==3&&a[0]=="auto"&&a[1]==activation.ToString()&&(a[2]=="on"||a[2]=="off")&&CanInsert(client,route)){
            autoPaste=a[2]=="on";
            Preference("auto-paste.txt",a[2]);return;
        }
        uint sequence;
        if(a.Length==4&&(a[0]=="copy"||a[0]=="paste")&&a[3]==activation.ToString()&&uint.TryParse(a[1],out sequence)){
            ReturnToChat(a[0]=="paste",sequence,a[2]);return;
        }
        if(a.Length!=3||a[0]!="drag"||dragging)return;
        BeginInvoke(new Action(delegate{DragFile(a);}));
    }
    void DragFile(string[] a){
        string file=LocalFile(a[1],a[2]);
        string used="";
        try{
            if(file!=null&&GetForegroundWindow()==Handle&&(MouseButtons&MouseButtons.Left)!=0){
                dragging=true;
                var d=new DataObject(DataFormats.FileDrop,new string[]{file});
                if(DoDragDrop(d,DragDropEffects.Copy)==DragDropEffects.Copy)used=a[1];
            }
        }catch(ExternalException){Notify("未完成拖放，请单击复制后粘贴。");}
        finally{
            dragging=false;
            web.CoreWebView2.PostWebMessageAsString("dragged|"+used);
        }
    }
    void Fail(Exception err){
        if(exiting)return;
        Directory.CreateDirectory(Path.Combine(Root,"work"));
        File.AppendAllText(Path.Combine(Root,"work","panel.log"),err.ToString()+Environment.NewLine);
        if(!probe)MessageBox.Show("聊天面板加载失败，请使用完整图库。详情见 work/panel.log。","StickerDock");
        Environment.ExitCode=2;Quit();
    }
    async Task ProbeClick(string app,string id,string preference,string expected){
        var core=web.CoreWebView2;
        probeAction="";
        core.PostWebMessageAsString("show|"+app+"|"+hot+"|"+id+"|"+preference+"|"+(id=="45"?"phone":"chat"));
        for(int i=0;i<50;i++){
            await Task.Delay(40);
            if(await core.ExecuteScriptAsync("session==='"+id+"'&&!pending&&!busy&&$('note').textContent===instruction()")=="true")break;
            if(i==49)throw new Exception("WebView2 session did not start: "+id);
        }
        await core.ExecuteScriptAsync("document.querySelector('.card').click()");
        for(int i=0;i<40&&probeAction=="";i++)await Task.Delay(35);
        if(probeAction!=expected+"|123|image|"+id)throw new Exception("WebView2 action: "+id+" "+probeAction);
    }
    async void RunProbe(){
        try{
            var core=web.CoreWebView2;
            await Task.Delay(500);
            var count=await core.ExecuteScriptAsync("document.getElementById('total').textContent");
            string test=await core.ExecuteScriptAsync("document.querySelector('#q').value='';search(true);true");
            await Task.Delay(450);
            var passed=await core.ExecuteScriptAsync("list.length>0&&!!list[0].id&&document.querySelector('img').complete");
            var path=(await core.ExecuteScriptAsync("Clarity.file(list[0])")).Trim('"');
            var id=(await core.ExecuteScriptAsync("list[0].id")).Trim('"');
            if(passed!="true"||test!="true"||LocalFile(id,path)==null||LocalFile(id,"../data/library.json")!=null)
                throw new Exception("WebView2 grid or drag payload check failed");
            if(LocalFile(id,"hd/../"+id+".png")!=null||LocalFile(id,"hd/"+id+".jpg")!=null||
                (File.Exists(Path.Combine(Root,"hd",id+".png"))&&!path.StartsWith("hd/")))
                throw new Exception("HD drag route");
            for(int i=0;i<128;i++){
                bool b=MayPaste((i&1)!=0,(i&2)!=0,(i&4)!=0,(i&8)!=0,(i&16)!=0,(i&32)!=0,(i&64)!=0);
                if(b!=(i==127))throw new Exception("paste gate");
            }
            int first=registered;
            if(CanInsert("QQ","phone")||CanInsert("QQ","checking")||CanInsert("QQ","unknown")||
               !CanInsert("QQ","chat")||!CanInsert("微信","chat")||!CanInsert("TIM","chat")||CanInsert("","chat"))
                throw new Exception("QQ route policy");
            var box=new System.Windows.Rect(40,60,820,670);
            if(!HeaderMatches(box,new System.Windows.Rect(753,118,84,18))||
                HeaderMatches(box,new System.Windows.Rect(750,420,84,18))||
                HeaderMatches(box,new System.Windows.Rect(80,115,84,18)))
                throw new Exception("QQ device marker must be in the header");
            string other="";
            foreach(int i in new[]{1,0,2,3,4}){
                if(i!=first&&SwitchShortcut(i,false)){other=hot;break;}
            }
            if(first<0||other==""||!SwitchShortcut(first,false))throw new Exception("shortcut selection");
            // Stub the final clipboard write and stop all actions at the native message receiver.
            var stub=await core.ExecuteScriptAsync("window.realPost=post; post=(op,data)=>op==='quickcopy'?Promise.resolve({mark:{count:1},sequence:123}):window.realPost(op,data);$('q').value='';true");
            if(stub!="true")throw new Exception("probe setup");
            await ProbeClick("QQ","41","on","paste");
            await ProbeClick("微信","42","on","paste");
            await ProbeClick("TIM","43","off","copy");
            await ProbeClick("","44","on","copy");
            await ProbeClick("QQ","45","on","copy");
            File.WriteAllText(Path.Combine(Root,"work","panel-test.txt"),count+" | "+hot+" > "+other+" > "+hot+" | "+path+" | 128 paste guard checks | QQ header and routing | WebView2 click messages 5/5 | x64 "+Marshal.SizeOf(typeof(Input)));
            Quit();
        }catch(Exception err){Fail(err);}
    }
    [STAThread] static int Main(string[] args){
        if(args.Length>0&&(args[0]=="--startup"||args[0]=="--link-state"||args[0]=="--set-links"))
            return DesktopLinks().Run(args,Shortcuts);
        if(args.Length<2||!Regex.IsMatch(args[0],@"\Ahttp://127\.0\.0\.1:[0-9]{2,5}/\z"))return 3;
        SetProcessDPIAware();
        bool test=args.Length>2&&args[2]=="--probe";
        bool background=args.Length>2&&args[2]=="--tray";
        var pid=int.Parse(args[1]);
        var previous=FindWindow(null,TitleFor(pid));
        if(!test&&previous!=IntPtr.Zero){if(!background)PostMessage(previous,Wake,IntPtr.Zero,IntPtr.Zero);return 0;}
        Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Picker(args[0],Process.GetProcessById(pid),test,background));
        return Environment.ExitCode;
    }
}
