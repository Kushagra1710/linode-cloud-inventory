terraform {
  required_version = ">= 1.7.0, < 2.0.0"

  required_providers {
    linode = {
      source  = "linode/linode"
      version = "~> 3.0"
    }
  }
}

provider "linode" {}

resource "linode_instance" "inventory_demo" {
  label           = var.label
  region          = var.region
  type            = var.instance_type
  image           = var.image
  authorized_keys = [trimspace(var.ssh_public_key)]
  tags            = ["inventory-demo"]
}

output "instance_id" {
  description = "ID of the resulting Linode instance."
  value       = linode_instance.inventory_demo.id
}

output "instance_label" {
  description = "Label shown by the inventory CLI."
  value       = linode_instance.inventory_demo.label
}
