import uuid
import os
def generate_app_name():
    return f"app-{uuid.uuid4().hex[:6]}"

def generate_files(app_name):
    base = os.path.dirname(os.path.dirname(__file__))
    template_dir = os.path.join(base, "templates")
    output_dir = os.path.join(base, "k8s-generated")
    os.makedirs(output_dir, exist_ok=True)
    
    files = ["deployment.yml", "service.yml", "ingress.yml"]
    generated=[]
    for file in files:
        with open(os.path.join(template_dir, file)) as f:
            content = f.read()
        
        content = content.replace("{{APP_NAME}}", app_name)
        out_path = os.path.join(output_dir,f"{app_name}-{file}")
        with open(out_path, "w") as f:
            f.write(content)
        generated.append(out_path)
    return generated