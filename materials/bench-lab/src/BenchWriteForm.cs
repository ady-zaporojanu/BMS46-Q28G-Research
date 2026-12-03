using System;
using System.IO;
using System.Drawing;
using System.Diagnostics;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace BmwLab {
public sealed class BenchButton : Button {
    protected override void OnPaint(PaintEventArgs e) {
        base.OnPaint(e);
        if(Enabled)return;
        e.Graphics.Clear(Color.FromArgb(25,35,49));
        using(var pen=new Pen(Color.FromArgb(72,88,108)))e.Graphics.DrawRectangle(pen,0,0,Width-1,Height-1);
        TextRenderer.DrawText(e.Graphics,Text,Font,ClientRectangle,Color.FromArgb(154,172,194),TextFormatFlags.HorizontalCenter|TextFormatFlags.VerticalCenter);
    }
}
public sealed class BenchCheckBox : CheckBox {
    protected override void OnPaint(PaintEventArgs e) {
        base.OnPaint(e);
        if(Enabled)return;
        var textArea=new Rectangle(20,0,Math.Max(0,Width-20),Height);
        using(var fill=new SolidBrush(BackColor))e.Graphics.FillRectangle(fill,textArea);
        TextRenderer.DrawText(e.Graphics,Text,Font,textArea,Color.FromArgb(154,172,194),TextFormatFlags.Left|TextFormatFlags.VerticalCenter);
    }
}
public sealed class BenchWriteForm : Form {
    readonly string serial;
    readonly TextBox bin=new TextBox(),full=new TextBox(),output=new TextBox();
    readonly Label summary=new Label(),status=new Label();
    readonly ProgressBar progress=new ProgressBar();
    readonly Button inspect=new BenchButton(),preflight=new BenchButton(),write=new BenchButton(),stop=new BenchButton(),verify=new BenchButton(),resume=new BenchButton(),folder=new BenchButton();
    readonly CheckBox reset=new BenchCheckBox();
    readonly TableLayoutPanel files=new TableLayoutPanel();
    readonly ComboBox mode=new ComboBox();
    CancellationTokenSource cancellation;
    bool busy;volatile bool armed;
    string sessionFolder;
    BenchVerificationSession verification;
    static readonly Color Accent=Color.FromArgb(81,210,187),Muted=Color.FromArgb(154,172,194);
    public BenchWriteForm(string selectedSerial) {
        serial=selectedSerial;
        Text="BMW Lab | Scriere partiala pe banc";
        ClientSize=new Size(1000,760);MinimumSize=new Size(920,740);StartPosition=FormStartPosition.CenterParent;
        Font=new Font("Segoe UI",10);BackColor=Color.FromArgb(17,24,35);ForeColor=Color.FromArgb(225,233,244);
        var root=new TableLayoutPanel {Dock=DockStyle.Fill,Padding=new Padding(24),ColumnCount=1,RowCount=10};
        foreach(int h in new[]{45,62,138,88,48,42,24}) root.RowStyles.Add(new RowStyle(SizeType.Absolute,h));
        root.RowStyles.Add(new RowStyle(SizeType.Percent,100));root.RowStyles.Add(new RowStyle(SizeType.Absolute,42));root.RowStyles.Add(new RowStyle(SizeType.Absolute,44));
        Controls.Add(root);
        root.Controls.Add(new Label {Text="SCRIERE PARTIALA / BMS46 Q28G",Font=new Font("Segoe UI",20,FontStyle.Bold),Dock=DockStyle.Fill},0,0);
        root.Controls.Add(new Label {Text="Profil pe banc: aceeasi calibrare, ECU 0000001. Verificare dupa restart pentru fiecare scriere.\r\nAdaptor: "+(String.IsNullOrEmpty(serial)?"neselectat":serial)+". Calibrarile modificate sunt blocate. Tensiunea nu este masurata de aplicatie.",ForeColor=Accent,Dock=DockStyle.Fill},0,1);
        files.Dock=DockStyle.Fill;files.ColumnCount=3;files.RowCount=3;
        files.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,145));files.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));files.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,100));
        AddFile("BIN de transferat",bin,0,"Alege partialul 32 KiB sau Full logic 256 KiB Q28G");
        AddFile("Referinta Full logic",full,1,"Alege copia Full logic verificata pentru ECU 0000001");
        files.RowStyles.Add(new RowStyle(SizeType.Percent,50));
        files.Controls.Add(new Label {Text="Mod scriere",Dock=DockStyle.Fill,TextAlign=ContentAlignment.MiddleLeft,ForeColor=Muted},0,2);
        mode.DropDownStyle=ComboBoxStyle.DropDownList;mode.Dock=DockStyle.Fill;mode.Margin=new Padding(3,8,3,3);
        mode.Items.AddRange(new object[]{"Normal — 9.600 baud","Fast — 125.000 baud (proba pe banc)"});mode.SelectedIndex=0;
        files.Controls.Add(mode,1,2);
        string known=Path.Combine(Program.Root,"reads","WBA00000000000001_BMS46_20261202_192807_514_29a15b9e_full_logical.bin");
        if(File.Exists(known)) full.Text=known;
        root.Controls.Add(files,0,2);
        summary.Dock=DockStyle.Fill;summary.Padding=new Padding(12);summary.BackColor=Color.FromArgb(25,35,49);summary.Text="1. Alege BIN-ul si verifica fisierul.\r\n2. Verificarea pe banc face doua citiri si salveaza backupul.\r\n3. Scrierea repeta verificarile; cere confirmarea inainte de transfer.";root.Controls.Add(summary,0,3);
        var actions=new FlowLayoutPanel {Dock=DockStyle.Fill,Padding=new Padding(0,5,0,0)};
        Configure(inspect,"Verifica fisierul",150);Configure(preflight,"Verifica pe banc",160);Configure(write,"Scrie aceeasi calibrare",215);Configure(stop,"Opreste",105);Configure(folder,"Deschide dovezile",170);
        write.BackColor=Color.FromArgb(35,117,213);
        actions.Controls.AddRange(new Control[]{inspect,preflight,write,stop,folder});root.Controls.Add(actions,0,4);
        status.Text="Deconectat. Deschiderea ferestrei nu acceseaza ECU.";status.Dock=DockStyle.Fill;status.TextAlign=ContentAlignment.MiddleLeft;root.Controls.Add(status,0,5);
        progress.Dock=DockStyle.Fill;root.Controls.Add(progress,0,6);
        output.Multiline=true;output.ReadOnly=true;output.ScrollBars=ScrollBars.Vertical;output.Dock=DockStyle.Fill;output.BackColor=Color.FromArgb(10,16,24);output.ForeColor=ForeColor;output.Font=new Font("Consolas",9);root.Controls.Add(output,0,7);
        reset.Text="Am oprit alimentarea bancului minimum 10 secunde si am repornit-o.";reset.Dock=DockStyle.Fill;root.Controls.Add(reset,0,8);
        var after=new FlowLayoutPanel {Dock=DockStyle.Fill};Configure(verify,"Verifica dupa restart",215);Configure(resume,"Reia verificarea unei scrieri salvate",320);after.Controls.AddRange(new Control[]{verify,resume});root.Controls.Add(after,0,9);
        inspect.Click+=(s,e)=>Inspect();
        preflight.Click+=async(s,e)=>await Run(false);
        write.Click+=async(s,e)=>await Run(true);
        verify.Click+=async(s,e)=>await Verify();
        stop.Click+=(s,e)=>Stop();
        reset.CheckedChanged+=(s,e)=>RefreshControls();
        resume.Click+=(s,e)=>Resume();
        folder.Click+=(s,e)=>{if(sessionFolder!=null) Process.Start("explorer.exe","\""+sessionFolder+"\"");};
        bin.TextChanged+=(s,e)=>{summary.Text="Fisier schimbat. Verifica din nou formatul si CRC-ul.";};
        FormClosing+=(s,e)=>{if(busy) {e.Cancel=true;status.Text="Operatie in curs. Asteapta finalizarea sau foloseste butonul Opreste.";}};
        RefreshControls();
    }
    void Configure(Button b,string text,int width) {b.Text=text;b.Width=width;b.Height=34;b.FlatStyle=FlatStyle.Flat;b.ForeColor=ForeColor;}
    void AddFile(string title,TextBox box,int row,string prompt) {
        files.RowStyles.Add(new RowStyle(SizeType.Percent,50));
        files.Controls.Add(new Label {Text=title,Dock=DockStyle.Fill,TextAlign=ContentAlignment.MiddleLeft,ForeColor=Muted},0,row);
        box.Dock=DockStyle.Fill;box.Margin=new Padding(3,10,3,3);box.BackColor=Color.FromArgb(25,35,49);box.ForeColor=ForeColor;files.Controls.Add(box,1,row);
        var browse=new Button();Configure(browse,"Alege...",90);browse.Margin=new Padding(3,8,3,3);files.Controls.Add(browse,2,row);
        browse.Click+=(s,e)=>{using(var dialog=new OpenFileDialog {Title=prompt,Filter="BIN (*.bin)|*.bin|Toate fisierele|*.*"}) if(dialog.ShowDialog(this)==DialogResult.OK) box.Text=dialog.FileName;};
    }
    void Post(Action action) {
        if(IsDisposed || Disposing) return;
        if(InvokeRequired) {try {BeginInvoke(action);} catch(InvalidOperationException) { }} else action();
    }
    void Append(string text) {Post(()=>{if(output.TextLength>45000)output.Text=output.Text.Substring(output.TextLength-25000);output.AppendText(text+Environment.NewLine);});}
    void RefreshControls() {
        files.Enabled=inspect.Enabled=resume.Enabled=!busy;
        preflight.Enabled=write.Enabled=!busy && serial=="DEMO0001";
        stop.Enabled=busy;reset.Enabled=!busy && verification!=null;
        verify.Enabled=!busy && verification!=null && reset.Checked;folder.Enabled=sessionFolder!=null;
    }
    bool Inspect() {
        try {
            var bytes=File.ReadAllBytes(bin.Text);var image=new Q28gWriteImage(bytes);
            summary.Text=(bytes.Length==32768?"Partial 32 KiB, baza 0x8000":"Full logic 256 KiB; se transfera doar calibrarea 0x8010–0xFFFF")+
                "\r\nQ28G · CRC valid · SHA-256 calibrare:\r\n"+image.CalibrationHash;
            return true;
        } catch(Exception ex) {summary.Text="Fisier respins: "+ex.Message;return false;}
    }
    void BeginOperation() {busy=true;armed=false;cancellation=new CancellationTokenSource();progress.Value=0;RefreshControls();}
    void EndOperation() {busy=false;armed=false;cancellation.Dispose();cancellation=null;RefreshControls();}
    void Progress(string message) {
        if(message.StartsWith("ARMING:")) armed=true;
        Post(()=>{
            Append(message);status.Text=message;
            if(message.StartsWith("ARMING:")) progress.Value=0;
            if(message.StartsWith("PROGRESS ")) {
                int slash=message.IndexOf('/'),bytes;
                if(slash>9 && Int32.TryParse(message.Substring(9,slash-9),out bytes)) progress.Value=Math.Max(0,Math.Min(100,bytes*100/32752));
            }
        });
    }
    bool Confirm(string path) {
        return (bool)Invoke(new Func<bool>(()=>{
            return MessageBox.Show(this,
                "Doua citiri identice, CRC valid si calibrare neschimbata.\r\nECU: WBA00000000000001 / Q28G\r\nBackup: "+path+
                "\r\n\r\nMod: "+mode.Text+". Aceeasi calibrare. Confirmi ca sursa bancului este stabila si doresti sa incepi?",
                "Incepe scrierea pe banc",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)==DialogResult.Yes;
        }));
    }
    async Task Run(bool writing) {
        if(!Inspect())return;
        string input=bin.Text,reference=full.Text;bool fast=mode.SelectedIndex==1;
        verification=null;reset.Checked=false;BeginOperation();
        try {
            int code=await Task.Run(()=>BenchWrite.Run(serial,input,reference,writing,cancellation.Token,
                path=>Post(()=>{sessionFolder=path;RefreshControls();Append("Dovezi: "+path);}),Progress,
                p=>Post(()=>progress.Value=p),Confirm,fast));
            if(code==2) status.Text="Anulat inainte de scriere. Backupurile au fost pastrate.";
            else if(code!=0) status.Text="Scriere intrerupta; starea ECU necesita verificare. Nu relua automat.";
            else if(!writing) status.Text="Verificare reusita. Doua citiri identice; backup salvat. Nu s-a scris in ECU.";
            else {
                verification=BenchVerificationSession.Load(sessionFolder);
                status.Text="Transfer incheiat. Opreste bancul minimum 10 secunde, reporneste si confirma mai jos.";
                Append("Scrierea NU este inca verificata dupa restart.");
            }
        } catch(OperationCanceledException) {status.Text=armed?"Oprit in etapa de scriere. Starea ECU necesita verificare.":"Verificare oprita; nu s-a inceput scrierea.";}
          catch(Exception ex) {status.Text=armed?"Operatie intrerupta; rezultat neconfirmat. Consulta dovezile.":"Verificare oprita: "+ex.Message;Append(ex.ToString());}
        finally {EndOperation();}
    }
    void Stop() {
        if(cancellation==null)return;
        if(armed && MessageBox.Show(this,"Intreruperea programarii poate lasa ECU-ul nefunctional. Opresti operatia?","Oprire programare",MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;
        cancellation.Cancel();status.Text="Oprire solicitata. Asteapta eliberarea interfetei.";
    }
    void Resume() {
        using(var pick=new OpenFileDialog {Title="Selecteaza write-result.json din sesiunea incheiata",Filter="Rezultat scriere (write-result.json)|write-result.json",InitialDirectory=Path.Combine(Program.Root,"evidence","bench_writer_native")}) {
            if(pick.ShowDialog(this)!=DialogResult.OK)return;
            try {verification=BenchVerificationSession.Load(Path.GetDirectoryName(pick.FileName));sessionFolder=verification.Folder;reset.Checked=false;status.Text="Sesiune incarcata. Confirma restartul bancului pentru doua citiri noi.";Append("Sesiune: "+sessionFolder);}
            catch(Exception ex) {verification=null;status.Text="Sesiune respinsa: "+ex.Message;}
            RefreshControls();
        }
    }
    async Task Verify() {
        if(verification==null || !reset.Checked)return;
        var current=verification;BeginOperation();
        try {
            status.Text="Verificare dupa restart: doua citiri noi, CRC si comparare cu transferul.";
            string report=await Task.Run(()=>current.Verify(true,cancellation.Token,s=>{if(s.StartsWith("PARTIAL PASS") || s.StartsWith("BIN:"))Append(s);},
                p=>Post(()=>{progress.Value=p.Percent;status.Text="Recitire "+p.Pass+"/2 · "+p.Percent+"%";})));
            status.Text="Calibrare verificata dupa restart: doua citiri identice, CRC valid si continut corect.";Append("Raport: "+report);reset.Checked=false;
        } catch(Exception ex) {status.Text="Verificare nefinalizata: "+ex.Message;Append(ex.ToString());reset.Checked=false;}
        finally {EndOperation();}
    }
}
}
