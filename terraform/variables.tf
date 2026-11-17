variable "label" {
  description = "A unique label for the demonstration instance."
  type        = string
  default     = "inventory-demo"
}

variable "region" {
  description = "A Linode region that supports the chosen instance type."
  type        = string
  default     = "in-maa"
}

variable "instance_type" {
  description = "The Linode instance plan."
  type        = string
  default     = "g6-nanode-1"
}

variable "image" {
  description = "The operating system image."
  type        = string
  default     = "linode/ubuntu24.04"
}

variable "ssh_public_key" {
  description = "An SSH public key only. Never pass a private key."
  type        = string

  validation {
    condition     = can(regex("^(ssh-ed25519|ssh-rsa|ecdsa-sha2-nistp(256|384|521)) [A-Za-z0-9+/=]+( +.*)?$", trimspace(var.ssh_public_key)))
    error_message = "Provide an OpenSSH public key such as the contents of id_ed25519.pub."
  }
}
