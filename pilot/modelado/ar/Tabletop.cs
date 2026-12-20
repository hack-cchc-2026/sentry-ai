// Single-purpose Wi-Fi preview. Serve only the three public model assets
// embedded at build time, on one IPv4 address and only while the QR is open.
using System;
using System.Drawing;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Windows.Forms;

sealed class Tabletop : Form {
    readonly string host = ResourceText("host"), prefix = ResourceText("prefix");
    readonly byte[] page = Resource("phone"), photo = Resource("photo"), model = Resource("model");
    readonly byte[] bits = Resource("matrix");
    readonly SemaphoreSlim slots = new SemaphoreSlim(8);
    readonly TcpListener listener;
    readonly byte[] network;
    volatile bool serving;
    int progress;
    string error;

    static byte[] Resource(string name) {
        using (var input = Assembly.GetExecutingAssembly().GetManifestResourceStream(name))
        using (var output = new MemoryStream()) {
            input.CopyTo(output);
            return output.ToArray();
        }
    }
    static string ResourceText(string name) { return Encoding.ASCII.GetString(Resource(name)); }

    Tabletop() {
        Text = "SENTRY | Costanera Center · AR iPhone";
        BackColor = Color.FromArgb(16, 17, 19);
        ForeColor = Color.White;
        DoubleBuffered = true;
        MinimumSize = new Size(530, 530);
        WindowState = FormWindowState.Maximized;
        ResizeRedraw = true;
        KeyDown += (sender,e) => { if(e.KeyCode==Keys.Escape) Close(); };
        var endpoint=host.Split(':');
        var ip=IPAddress.Parse(endpoint[0]);
        network=ip.GetAddressBytes();
        listener=new TcpListener(ip, int.Parse(endpoint[1]));
        listener.ExclusiveAddressUse=true;
        Shown += (sender,e) => {
            try {
                listener.Start(12);
                serving=true;
                new Thread(Accept){IsBackground=true}.Start();
            } catch(SocketException) {
                error="La dirección Wi-Fi cambió o el puerto está ocupado.";
            }
            Invalidate();
        };
        FormClosing += (sender,e) => { serving=false; listener.Stop(); };
    }

    void Accept() {
        while(serving) {
            try {
                var client=listener.AcceptTcpClient();
                var remote=((IPEndPoint)client.Client.RemoteEndPoint).Address.GetAddressBytes();
                if(remote[0]!=network[0] || remote[1]!=network[1] || remote[2]!=network[2] || !slots.Wait(0)) {
                    client.Close();
                    continue;
                }
                ThreadPool.QueueUserWorkItem(o=>{
                    using(client) {
                        try { Serve(client,remote[3]!=network[3]); }
                        catch(IOException) {}
                        catch(SocketException) {}
                        catch(ObjectDisposedException) {}
                        catch(InvalidOperationException) {}
                        finally { slots.Release(); }
                    }
                });
            } catch(SocketException) {
                if(serving) Thread.Sleep(150);
            } catch(ObjectDisposedException) { return; }
        }
    }
    static void Send(NetworkStream stream, string status, string mime, int length, string extra) {
        var header=Encoding.ASCII.GetBytes("HTTP/1.1 "+status+"\r\nContent-Type: "+mime+
            "\r\nContent-Length: "+length+"\r\nCache-Control: no-store\r\nConnection: close\r\n"+
            "Referrer-Policy: no-referrer\r\nX-Content-Type-Options: nosniff\r\n"+
            "Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; "+
            "frame-ancestors 'none'; base-uri 'none'; form-action 'none'\r\n"+extra+"\r\n");
        stream.Write(header,0,header.Length);
    }
    void Serve(TcpClient client,bool external) {
        client.ReceiveTimeout=4500;
        client.SendTimeout=10000;
        var stream=client.GetStream();
        var header=new byte[8192];
        int count=0;
        var start=DateTime.UtcNow;
        while(true) {
            if(count==header.Length || (DateTime.UtcNow-start).TotalSeconds>6) return;
            int n=stream.Read(header,count,header.Length-count);
            if(n<=0) return;
            count+=n;
            if(count>=4 && header[count-4]==13 && header[count-3]==10 && header[count-2]==13 && header[count-1]==10)break;
        }
        var lines=Encoding.ASCII.GetString(header,0,count).Split(new[]{"\r\n"},StringSplitOptions.None);
        var request=lines[0].Split(' ');
        string authority=null,range=null;
        foreach(var line in lines) {
            if(line.StartsWith("Host:",StringComparison.OrdinalIgnoreCase)) {
                if(authority!=null)return;
                authority=line.Substring(5).Trim();
            }
            if(line.StartsWith("Range:",StringComparison.OrdinalIgnoreCase))range=line.Substring(6).Trim();
        }
        if(authority!=host || request.Length!=3 || (request[0]!="HEAD" && request[0]!="GET")) {
            Send(stream,"403 Forbidden","text/plain",0,"");return;
        }
        string path=request[1],mime;
        byte[] data;
        if(path==prefix) { mime="text/html; charset=utf-8"; data=page; }
        else if(path==prefix+"Conjunto.jpg") { mime="image/jpeg"; data=photo; }
        else if(path==prefix+"Costanera.usdz") { mime="model/vnd.usdz+zip"; data=model; }
        else { Send(stream,"404 Not Found","text/plain",0,"");return; }
        int lo=0,hi=data.Length-1;
        string extra="Accept-Ranges: bytes\r\n";
        if(data==model)extra+="Content-Disposition: inline; filename=\"Costanera.usdz\"\r\n";
        if(range!=null) {
            var parts=range.StartsWith("bytes=",StringComparison.OrdinalIgnoreCase)?range.Substring(6).Split('-'):new string[0];
            bool valid=parts.Length==2;
            if(valid && parts[0]=="") {
                int last;
                valid=int.TryParse(parts[1],out last) && last>0;
                if(valid)lo=Math.Max(0,data.Length-last);
            } else if(valid)valid=int.TryParse(parts[0],out lo) && (parts[1]=="" || int.TryParse(parts[1],out hi));
            hi=Math.Min(data.Length-1,hi);
            if(!valid || lo<0 || lo>hi) {
                Send(stream,"416 Range Not Satisfiable",mime,0,"Content-Range: bytes */"+data.Length+"\r\n");return;
            }
            extra+="Content-Range: bytes "+lo+"-"+hi+"/"+data.Length+"\r\n";
        }
        Send(stream,range==null?"200 OK":"206 Partial Content",mime,hi-lo+1,extra);
        if(request[0]=="HEAD")return;
        stream.Write(data,lo,hi-lo+1);
        if(external && (data==page || data==model)){
            int state=data==page?1:2;
            if(serving)BeginInvoke((Action)(()=>{progress=Math.Max(progress,state);Invalidate();}));
        }
    }

    protected override void OnPaint(PaintEventArgs e) {
        base.OnPaint(e);
        var g=e.Graphics;
        int w=ClientSize.Width,h=ClientSize.Height,m=(int)Math.Sqrt(bits.Length);
        int step=Math.Max(1,Math.Min(w-52,h-228)/m);
        int side=m*step,x=(w-side)/2,y=(h-side)/2;
        var fmt=new StringFormat{Alignment=StringAlignment.Center,LineAlignment=StringAlignment.Center};
        Action<string,int,float,Brush,FontStyle> label=(str,cy,sz,brush,style)=>{
            using(var font=new Font("Segoe UI",Math.Min(sz,w/29f),style,GraphicsUnit.Pixel))
                g.DrawString(str,font,brush,new RectangleF(0,cy-23,w,46),fmt);
        };
        label("S E N T R Y     /     i P H O N E",y-84,15,Brushes.Wheat,FontStyle.Bold);
        label("Costanera Center",y-44,34,Brushes.WhiteSmoke,FontStyle.Bold);
        if(!serving) {
            label(error??"Iniciando la vista local…",h/2,18,Brushes.Wheat,FontStyle.Regular);
            return;
        }
        g.FillRectangle(Brushes.White,x,y,side,side);
        for(int j=0;j<m;j++)for(int i=0;i<m;i++)if(bits[j*m+i]!=0)
            g.FillRectangle(Brushes.Black,x+i*step,y+j*step,step,step);
        label("Escanea una vez y toca «Colocar en mi espacio»",y+side+30,20,Brushes.WhiteSmoke,FontStyle.Regular);
        label(progress==0?"Misma Wi-Fi que el PC  ·  Abre con Safari":
              progress==1?"Página abierta desde la red local":"Modelo solicitado desde la red local",
              y+side+61,16,Brushes.Wheat,FontStyle.Regular);
        label("Esc  ·  Cerrar y detener el acceso local",y+side+88,14,Brushes.Silver,FontStyle.Regular);
    }
    [STAThread] static void Main() {
        Application.EnableVisualStyles();
        Application.Run(new Tabletop());
    }
}
