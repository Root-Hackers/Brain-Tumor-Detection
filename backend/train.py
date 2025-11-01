import torch
import torch.nn as nn
import torch.optim as optim
from torchvision import datasets, transforms, models
from torch.utils.data import DataLoader
import os
from tqdm import tqdm

# Check GPU availability
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Using device: {device}")

# Enhanced transforms for better generalization
transform_train = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.RandomHorizontalFlip(p=0.5),
    transforms.RandomRotation(20),
    transforms.RandomAffine(degrees=0, translate=(0.1, 0.1)),
    transforms.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.3, hue=0.1),
    transforms.RandomPerspective(distortion_scale=0.2, p=0.5),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                       std=[0.229, 0.224, 0.225])
])

transform_val = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                       std=[0.229, 0.224, 0.225])
])

# Dataset paths (adjust according to Kaggle dataset structure)
data_dir = 'Brain_Tumor_MRI_Dataset'  # Your extracted dataset folder

# Load datasets
print("Loading datasets...")
train_dataset = datasets.ImageFolder(
    os.path.join(data_dir, 'Training'), 
    transform=transform_train
)
val_dataset = datasets.ImageFolder(
    os.path.join(data_dir, 'Testing'), 
    transform=transform_val
)

# Reduced batch size for 4GB GPU
train_loader = DataLoader(
    train_dataset, 
    batch_size=16,  # Small batch for memory efficiency
    shuffle=True,
    num_workers=2,
    pin_memory=True
)
val_loader = DataLoader(
    val_dataset, 
    batch_size=16, 
    shuffle=False,
    num_workers=2,
    pin_memory=True
)

print(f"Training samples: {len(train_dataset)}")
print(f"Validation samples: {len(val_dataset)}")
print(f"Classes: {train_dataset.classes}")

# Load pretrained ResNet50 (more powerful than ResNet34)
model = models.resnet50(weights='IMAGENET1K_V1')

# Initially, only the final fully connected layer is trainable
for param in model.parameters():
    param.requires_grad = False

# Unfreeze only the last residual block (layer4) initially
for param in model.layer4.parameters():
    param.requires_grad = True

# Also make the final fc layer trainable
for param in model.fc.parameters():
    param.requires_grad = True

# Replace final layer for brain tumor classification with more complex head
num_classes = len(train_dataset.classes)
num_ftrs = model.fc.in_features
model.fc = nn.Sequential(
    nn.Dropout(0.5),
    nn.Linear(num_ftrs, 512),
    nn.ReLU(),
    nn.Dropout(0.4),
    nn.Linear(512, 256),
    nn.ReLU(),
    nn.Dropout(0.3),
    nn.Linear(256, num_classes)
)

model = model.to(device)

# Loss and optimizer
criterion = nn.CrossEntropyLoss()

# Use different learning rates for different parts of the model
optimizer = optim.Adam([
    {'params': model.layer4.parameters(), 'lr': 1e-5},  # Lower LR for pre-trained layers
    {'params': model.fc.parameters(), 'lr': 1e-3}       # Higher LR for new layers
])
scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=20, eta_min=1e-6)

# Function to progressively unfreeze layers
def unfreeze_layers(model, epoch):
    """
    Progressively unfreeze layers during training based on the epoch
    """
    if epoch == 3:  # Start unfreezing layer3 at epoch 3
        for param in model.layer3.parameters():
            param.requires_grad = True
    elif epoch == 6:  # Start unfreezing layer2 at epoch 6
        for param in model.layer2.parameters():
            param.requires_grad = True

# Initialize the optimizer with base learning rates
base_lrs = {'layer4': 1e-5, 'fc': 1e-3}
optimizer = optim.Adam([
    {'params': model.layer4.parameters(), 'lr': base_lrs['layer4']},  # Lower LR for pre-trained layers
    {'params': model.fc.parameters(), 'lr': base_lrs['fc']}          # Higher LR for new layers
])

# Cosine annealing scheduler
scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=20, eta_min=1e-6)

# Learning rate warmup function
def adjust_learning_rate(optimizer, epoch, base_lrs):
    if epoch < 3:  # Warmup for first 3 epochs
        warmup_factor = (epoch + 1) / 3.0
        for i, param_group in enumerate(optimizer.param_groups):
            if i == 0:  # layer4 parameters
                param_group['lr'] = base_lrs['layer4'] * warmup_factor
            elif i == 1:  # fc parameters
                param_group['lr'] = base_lrs['fc'] * warmup_factor
    else:
        # Cosine annealing will handle the rest
        pass

# Label smoothing function
def label_smooth_loss(pred, target, smoothing=0.1):
    num_classes = pred.size(-1)
    one_hot = torch.zeros_like(pred).scatter_(1, target.unsqueeze(1), 1)
    smooth_one_hot = one_hot * (1 - smoothing) + (1 - one_hot) * smoothing / (num_classes - 1)
    log_prob = torch.nn.functional.log_softmax(pred, dim=1)
    return torch.mean(torch.sum(-smooth_one_hot * log_prob, dim=1))

# Training function
def train_epoch(model, loader, criterion, optimizer, device):
    model.train()
    running_loss = 0.0
    correct = 0
    total = 0
    
    for inputs, labels in tqdm(loader, desc="Training"):
        inputs, labels = inputs.to(device), labels.to(device)
        
        optimizer.zero_grad()
        outputs = model(inputs)
        
        # Use label smoothing loss instead of standard cross-entropy
        loss = label_smooth_loss(outputs, labels, smoothing=0.1)
        loss.backward()
        optimizer.step()
        
        running_loss += loss.item()
        _, predicted = torch.max(outputs.data, 1)
        total += labels.size(0)
        correct += (predicted == labels).sum().item()
        
        # Clear cache to prevent memory buildup
        if device.type == 'cuda':
            torch.cuda.empty_cache()
    
    epoch_loss = running_loss / len(loader)
    epoch_acc = 100 * correct / total
    return epoch_loss, epoch_acc

# Validation function
def validate(model, loader, criterion, device):
    model.eval()
    running_loss = 0.0
    correct = 0
    total = 0
    
    with torch.no_grad():
        for inputs, labels in tqdm(loader, desc="Validation"):
            inputs, labels = inputs.to(device), labels.to(device)
            
            outputs = model(inputs)
            # Use regular cross entropy for validation
            val_loss = nn.CrossEntropyLoss()(outputs, labels)
            
            running_loss += val_loss.item()
            _, predicted = torch.max(outputs.data, 1)
            total += labels.size(0)
            correct += (predicted == labels).sum().item()
    
    epoch_loss = running_loss / len(loader)
    epoch_acc = 100 * correct / total
    return epoch_loss, epoch_acc

# Training loop
print("\nStarting training...")
num_epochs = 20  # Reduced from 25 to keep training under 30 mins
best_acc = 0.0
patience_counter = 0
early_stop_patience = 5  # Stop if no improvement for 5 epochs

for epoch in range(num_epochs):
    print(f"\nEpoch {epoch+1}/{num_epochs}")
    
    # Check if we need to unfreeze more layers
    unfreeze_layers(model, epoch)
    
    # Recreate optimizer if more layers have been unfrozen to include them
    if epoch == 3:
        print("Unfreezing layer3 at epoch 3...")
        optimizer = optim.Adam([
            {'params': list(model.layer4.parameters()) + list(model.layer3.parameters()), 'lr': 1e-5},
            {'params': model.fc.parameters(), 'lr': 1e-3}
        ])
        scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=num_epochs-epoch, eta_min=1e-6)
    elif epoch == 6:
        print("Unfreezing layer2 at epoch 6...")
        optimizer = optim.Adam([
            {'params': list(model.layer4.parameters()) + list(model.layer3.parameters()), 'lr': 1e-5},
            {'params': list(model.layer2.parameters()), 'lr': 5e-6},
            {'params': model.fc.parameters(), 'lr': 1e-3}
        ])
        scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=num_epochs-epoch, eta_min=1e-6)
    
    # Apply learning rate warmup
    adjust_learning_rate(optimizer, epoch, base_lrs)
    
    train_loss, train_acc = train_epoch(
        model, train_loader, criterion, optimizer, device
    )
    val_loss, val_acc = validate(
        model, val_loader, criterion, device
    )
    
    print(f"Train Loss: {train_loss:.4f}, Train Acc: {train_acc:.2f}%")
    print(f"Val Loss: {val_loss:.4f}, Val Acc: {val_acc:.2f}%")
    
    # Learning rate scheduling
    scheduler.step()
    
    # Save best model
    if val_acc > best_acc:
        best_acc = val_acc
        torch.save({
            'epoch': epoch,
            'model_state_dict': model.state_dict(),
            'optimizer_state_dict': optimizer.state_dict(),
            'val_acc': val_acc,
            'classes': train_dataset.classes
        }, 'best_brain_tumor_model.pth')
        print(f"✓ Model saved with accuracy: {val_acc:.2f}%")
        patience_counter = 0  # Reset patience counter when we get a better model
    else:
        patience_counter += 1
    
    # Early stopping
    if patience_counter >= early_stop_patience:
        print(f"No improvement for {early_stop_patience} epochs. Early stopping...")
        break

print(f"\nTraining completed! Best validation accuracy: {best_acc:.2f}%")
